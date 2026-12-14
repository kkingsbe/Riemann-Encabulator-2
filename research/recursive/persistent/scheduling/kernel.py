"""Portable conditional elimination programs on coefficients of a polynomial identity."""
from collections import Counter
from math import gcd, lcm

from ..library import digest, require
from ...integrals.fields import add, encode, monomials
from ...integrals.solver import columns, inputs
from .pivots import eliminate, prepare, scaled

KIND = 'rank-witness-v1'
DEFAULT = (100, 'fresh', 'rare')


def learn(case, coefficient=-1, plan=DEFAULT):
    require(case['degree'] in (4, 5) and not case.get('known'), 'unsupported task')
    node, labels = prepare(case)
    result = eliminate(node, plan, coefficient=coefficient)
    if len(result['tape']) < len(node.terms)-1:
        return result, None, 1
    # The final pivot would leave no free variable. One independent test suffices instead.
    steps = [[list(labels[i]), j] for i, j in result['tape'][:len(node.terms)-1]]
    body = dict(type=KIND, degree=case['degree'], steps=steps)
    return result, body, 2*len(steps)


def validate(body):
    require(type(body) is dict and set(body) == {'type', 'degree', 'steps'} and body['type'] == KIND
            and type(body['degree']) is int and body['degree'] in (4, 5), 'bad plan type')
    n = len(monomials(body['degree']))
    require(type(body['steps']) is list and len(body['steps']) == n-1, 'incomplete schedule')
    rows, cols = set(), set()
    for pair in body['steps']:
        require(type(pair) is list and len(pair) == 2, 'invalid instruction')
        e, j = pair
        require(type(e) is list and len(e) == 3 and all(type(k) is int and k >= 0 for k in e)
                and type(j) is int and 0 <= j < n and tuple(e) not in rows and j not in cols,
                'invalid pivot')
        rows.add(tuple(e))
        cols.add(j)
    return n


class Program:
    """Gather only requested derivative rows. Cache geometry, never field coefficients."""
    def __init__(self, body):
        self.n = validate(body)
        self.key = digest(body)
        self.degree = body['degree']
        self.steps = [(tuple(e), j) for e, j in body['steps']]
        self.terms = monomials(self.degree)
        self.index = {e: j for j, e in enumerate(self.terms)}
        self.gather = {}

    def slots(self, i, exponent, charges):
        key = i, exponent
        if key not in self.gather:
            entries = []
            charges['compile'] += len(self.steps)
            for r, (e, _) in enumerate(self.steps):
                u = tuple(x-y+(k == i) for k, (x, y) in enumerate(zip(e, exponent)))
                if u[i] > 0 and u in self.index:
                    entries.append((r, self.index[u], u[i]))
            self.gather[key] = entries
        return self.gather[key]

    def assemble(self, field, charges):
        rows = [{} for _ in self.steps]
        for i, poly in enumerate(field):
            for e, v in poly.items():
                slots = self.slots(i, e, charges)
                charges['build'] += 1+len(slots)
                for r, j, factor in slots:
                    add(rows[r], j, factor*v)
        return rows

    def execute(self, case, coefficient=-1, *, repair=False, ceiling=None):
        """A failed trial supplies no answer. Always charge any work before failure."""
        require(case['degree'] == self.degree and not case.get('known') and coefficient == -1,
                'wrong plan, premise or factor')
        field, terms = inputs(case)
        cost = Counter(bind=self.n)
        rows = self.assemble(field, cost)
        active = [set() for _ in terms]
        for r, row in enumerate(rows):
            cost['bind'] += len(row)
            for j in row:
                active[j].add(r)
        assignments, edits = [], []
        order = list(range(len(rows)))
        wanted = [j for _, j in self.steps]

        def finish(outcome, answer=None):
            new = None
            if edits and answer is not None:
                new = dict(type=KIND, degree=self.degree,
                           steps=[[list(self.steps[r][0]), j] for r, j in zip(order, wanted)])
                validate(new)
            return dict(outcome=outcome, answer=answer, charges=dict(cost), work=sum(cost.values()),
                        pivots=len(assignments), key=self.key, edits=edits, successor=new)

        for pos in range(len(order)):
            i, j = order[pos], wanted[pos]
            row = rows[i]
            cost['guard'] += 1
            if not row.get(j):
                if not repair:
                    return finish('missing')
                # Swap in a row still containing this pivot. If the column
                # disappeared, repivot in this row and preserve distinct columns.
                if active[j]:
                    cost['repair'] += len(active[j])+len(order)-pos
                    r = min(active[j], key=lambda k: (len(rows[k]), k))
                    other = order.index(r, pos)
                    order[other], order[pos] = i, r
                    i, row = r, rows[r]
                elif row:
                    cost['repair'] += len(row)+len(order)-pos
                    k = min(row, key=lambda k: (len(active[k]), k))
                    if k in wanted[pos+1:]:
                        wanted[wanted.index(k, pos+1)] = j
                    wanted[pos] = j = k
                else:
                    return finish('missing')
                edits.append([pos, i, j])
            if ceiling is not None:
                cost['meter'] += 1
                if sum(cost.values()) - cost['compile'] > ceiling:
                    return finish('cut')
            ratios = [(k, scaled(coefficient*v, row[j])) for k, v in row.items() if k != j]
            assignments.append((j, ratios))
            cost['ratio'] += len(row)+len(ratios)
            for k in row:
                active[k].remove(i)
            for r in active[j]:
                other = rows[r]
                v = other.pop(j)
                cost['delete'] += 1
                for k, factor in ratios:
                    new = other.get(k, 0) + factor*v
                    cost['update'] += 3
                    if new:
                        if k not in other:
                            active[k].add(r)
                            cost['incidence'] += 1
                        other[k] = new
                    else:
                        del other[k]
                        active[k].remove(r)
                        cost['incidence'] += 1
        # Every pivot was present and distinct. Solve this codimension-one system.
        free, = set(range(self.n)) - {j for j, _ in assignments}
        vals = {free: 1}
        for j, ratios in reversed(assignments):
            vals[j] = sum(f*vals[k] for k, f in ratios)
            cost['lift'] += 1+len(ratios)
        scale = lcm(*(v.denominator for v in vals.values()))
        coeffs = {j: int(v*scale) for j, v in vals.items() if v}
        divisor = gcd(*coeffs.values())
        if coeffs[min(coeffs)] < 0:
            divisor *= -1
        poly = {terms[j]: c//divisor for j, c in coeffs.items()}
        cost['lift'] += self.n+3*len(poly)
        checks, w = columns(field, tuple(poly))
        total = {}
        cost['verify'] += w
        for v, col in zip(poly.values(), checks):
            cost['verify'] += len(col)
            for e, a in col.items():
                add(total, e, v*a)
        if total:
            return finish('full_rank', [])
        return finish('witness', encode(poly))
