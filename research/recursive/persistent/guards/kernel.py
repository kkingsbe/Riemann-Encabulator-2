"""Monitor intermediate equations, then either fall back or extend their independent span."""
from collections import Counter
from math import gcd, lcm

from ..library import require
from ..scheduling.kernel import KIND, validate
from ..scheduling.pivots import scaled
from ...integrals.fields import add, encode
from ...integrals.solver import columns, inputs


def lift(assignments, terms, j, field, cost):
    """Lift the free coordinate j. Compute the full derivative even for repairs."""
    values = {j: 1}
    for k, ratios in reversed(assignments):
        values[k] = sum(a*values.get(i, 0) for i, a in ratios)
        cost['lift'] += 1+len(ratios)
    scale = lcm(*(x.denominator for x in values.values()))
    coeffs = {i: int(x*scale) for i, x in values.items() if x}
    div = gcd(*coeffs.values())
    if coeffs[min(coeffs)] < 0:
        div *= -1
    poly = {terms[i]: v//div for i, v in coeffs.items()}
    cost['lift'] += len(terms)+3*len(poly)
    checks, w = columns(field, tuple(poly))
    total = {}
    cost['verify'] += w
    for v, col in zip(poly.values(), checks):
        cost['verify'] += len(col)
        for e, a in col.items():
            add(total, e, v*a)
    return poly, total


def new_equation(program, field, exponent, assignments, cost):
    """Gather a row outside the selected block and express it in the live coordinates."""
    row = {}
    for i, f in enumerate(field):
        for b, v in f.items():
            cost['gather'] += 1
            u = tuple(e-x+(h == i) for h, (e, x) in enumerate(zip(exponent, b)))
            if u[i] > 0 and u in program.index:
                add(row, program.index[u], u[i]*v)
                cost['gather'] += 1
    for j, ratios in assignments:
        cost['project'] += 1
        v = row.pop(j, 0)
        if v:
            for k, a in ratios:
                add(row, k, a*v)
                cost['project'] += 3
    return row


def execute(program, case, coefficient, *, ceiling, mode, recover, guard, rules, cut,
            remedies=None, omit=None):
    """An exact zero after independent pivots is a dependence certificate.

    Row and column swaps are still legal. A missing requested pivot by itself
    never triggers a guard. In recovery mode keep every independent pivot.
    """
    require(case['degree'] == program.degree and coefficient == -1 and not case.get('known'),
            'wrong task')
    require(mode in ('off', 'all', 'learned'), 'bad guard mode')
    field, terms = inputs(case)
    n = len(terms)
    cost = Counter(bind=n)
    rows = program.assemble(field, cost)
    order = list(range(n-1))
    wanted = [j for _, j in program.steps]
    assignments, tape, edits, zeros, admissions = [], [], [], [], []
    key, previous = guard
    watch = set(previous['positions']) if previous else set()
    if mode == 'learned':
        cost['dispatch'] += 1+len(watch)
    removed = set()
    probes, learned = [], []

    def finish(outcome, answer=None):
        successor = None
        if answer is not None and len(tape) == n-1 and (edits or zeros):
            successor = dict(type=KIND, degree=program.degree, steps=tape)
            validate(successor)
        return dict(key=program.key, outcome=outcome, answer=answer, edits=edits,
                    pivots=len(assignments), steps=tape, zeros=zeros, guard=key,
                    admissions=admissions, remedies=learned, probes=probes,
                    successor=successor, charges=dict(cost),
                    work=sum(cost.values()))

    def fail(r, early):
        require(not rows[r] and r not in removed, 'invalid dependency')
        removed.add(r)
        # A verifier can reconstruct this exact equation from the first at pivots.
        zeros.append(dict(row=r, at=len(tape), early=early))
        if mode == 'learned':
            admission = rules.admit(program.degree, r, cost, suppress=(cut == r))
            if admission:
                admissions.append(admission)
        return not recover

    def monitor(r):
        if mode == 'off':
            return False
        if mode == 'learned':
            cost['membership'] += 1
            if r not in watch:
                return False
        cost['inspect'] += 1
        return not rows[r] and fail(r, True)

    active = [set() for _ in terms]
    for r, row in enumerate(rows):
        if monitor(r):
            return finish('dependent')
        cost['bind'] += len(row)
        for j in row:
            active[j].add(r)

    def pivot(e, j, row):
        require(row.get(j), 'zero pivot')
        ratios = [(k, scaled(coefficient*v, row[j])) for k, v in row.items() if k != j]
        assignments.append((j, ratios))
        tape.append([list(e), j])
        cost['ratio'] += len(row)+len(ratios)
        return ratios

    for pos in range(len(order)):
        i, j = order[pos], wanted[pos]
        if i in removed:
            continue
        row = rows[i]
        cost['guard'] += 1
        if not row.get(j):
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
                if fail(i, False):
                    return finish('dependent')
                continue
            edits.append([pos, i, j])
        if ceiling is not None:
            cost['meter'] += 1
            # Use the same arithmetic limit across guards and charge observation separately.
            if sum(v for k, v in cost.items() if k not in OVERHEAD) > ceiling:
                return finish('cut')
        ratios = pivot(program.steps[i][0], j, row)
        for k in row:
            active[k].remove(i)
        for r in sorted(active[j]):
            other = rows[r]
            v = other.pop(j)
            cost['delete'] += 1
            for k, factor in ratios:
                new = other.get(k, 0)+factor*v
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
            if monitor(r):
                return finish('dependent')

    free = set(range(n)) - {j for j, _ in assignments}
    require(len(free) == len(removed)+1, 'inconsistent residual')
    pending = iter(sorted(removed))
    while free:
        lost = next(pending, None)
        if remedies is not None and lost is not None:
            rule, e = remedies.propose(program.key, lost, cost)
            if rule:
                extra = new_equation(program, field, e, assignments, cost)
                require(extra.keys() <= free, 'bad remedy projection')
                probes.append(dict(key=rule, row=lost, at=len(tape), used=bool(extra)))
                if extra:
                    cost['select'] += len(extra)
                    j = min(extra)
                    pivot(e, j, extra)
                    free.remove(j)
                    continue
        j = min(free)
        poly, residual = lift(assignments, terms, j, field, cost)
        if not residual:
            return finish('witness', encode(poly))
        if len(free) == 1:
            return finish('full_rank', [])
        # The full derivative contradicts this vector. Use one nonzero component
        # to find a new independent row, with the chosen free coordinate as pivot.
        cost['select'] += len(residual)
        exponent = min(residual)
        row = new_equation(program, field, exponent, assignments, cost)
        require(row.keys() <= free and row.get(j) and
                row[j]*poly[terms[j]] == residual[exponent], 'bad replacement')
        pivot(exponent, j, row)
        free.remove(j)
        if remedies is not None:
            item = remedies.learn(program.key, lost, exponent, cost, suppress=omit == lost)
            if item:
                learned.append(item)


OVERHEAD = {'compile', 'membership', 'inspect', 'synthesis', 'dispatch'}
