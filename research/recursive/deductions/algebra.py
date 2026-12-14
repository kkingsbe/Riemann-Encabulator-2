"""Fraction-free elimination, exact lifting and local derivation tapes."""
from fractions import Fraction
from heapq import heappop, heappush
from math import gcd, lcm

from ..integrals.fields import add, encode, require
from ..integrals.solver import columns, sparse

ATOMS = 'ZRLTDS'
FIXED = ('complete',)


def cancel(target, pivot, j):
    """Replace target by a nonzero multiple of itself plus a multiple of pivot."""
    g = gcd(pivot[j], target[j])
    a, b = pivot[j]//g, target[j]//g
    result = {k: a*v for k, v in target.items()}
    for k, v in pivot.items():
        add(result, k, -b*v)
    g = gcd(*result.values())
    if g > 1:
        result = {k: v//g for k, v in result.items()}
    return result, len(target)+len(pivot)+2*len(result)


class System:
    """Rows are immutable between pivots. Clones share only immutable payloads."""
    def __init__(self, field, terms):
        self.field, self.terms = field, terms
        matrix, setup = columns(field, terms)
        ids = sorted(set().union(*matrix))
        index = {e: i for i, e in enumerate(ids)}
        self.rows = {i: {} for i in range(len(ids))}
        self.cols = {}
        for j, col in enumerate(matrix):
            self.cols[j] = {index[e] for e in col}
            for e, a in col.items():
                self.rows[index[e]][j] = a
        self.cost = len(terms)+setup+sum(map(len, matrix))
        self.lift = []

    def clone(self):
        other = object.__new__(System)
        other.field, other.terms = self.field, self.terms
        other.rows = self.rows.copy()
        other.cols = {j: rows.copy() for j, rows in self.cols.items()}
        other.lift = self.lift.copy()
        other.cost = self.cost
        return other

    def sweep(self, op):
        """Saturate one local rule. Short and complete are conventional controls."""
        require(op in (*ATOMS, *FIXED), 'unknown instruction')
        queue, tape = [], []
        before = self.cost
        self.cost += 1
        if op == 'D':
            # Bucket by identical support. A cancellation strictly shortens a row.
            first = {}
            todo = list(sorted(self.rows, reverse=True))
            while todo:
                i = todo.pop()
                row = self.rows[i]
                self.cost += 1+len(row)
                if len(row) < 2:
                    continue
                key = tuple(sorted(row))
                if key not in first:
                    first[key] = i
                    continue
                k = first[key]
                new, bill = cancel(row, self.rows[k], key[0])
                self.cost += bill+len(row)
                for j in row:
                    if j not in new:
                        self.cols[j].remove(i)
                if new:
                    self.rows[i] = new
                    todo.append(i)
                else:
                    del self.rows[i]
                tape.append([i, k])
            return tape, self.cost-before

        def allowed(n):
            if op == 'S':
                return n <= 2
            if op == 'complete':
                return True
            return n == {'Z': 1, 'R': 2, 'T': 3}[op]

        def consider(i):
            if op != 'L' and i in self.rows:
                size = len(self.rows[i])
                if allowed(size):
                    heappush(queue, (size, i))

        def touch(j):
            if op == 'L' and len(self.cols[j]) == 1:
                heappush(queue, (1, j))

        if op == 'L':
            self.cost += len(self.cols)
            for j in self.cols:
                touch(j)
        else:
            self.cost += len(self.rows)
            for i in self.rows:
                consider(i)
        while queue:
            size, key = heappop(queue)
            self.cost += 1
            if op == 'L':
                j = key
                if len(self.cols.get(j, ())) != 1:
                    continue
                i, = self.cols[j]
            else:
                i = key
                if i not in self.rows or len(self.rows[i]) != size:
                    continue
                self.cost += size
                j = min(self.rows[i], key=lambda x: (len(self.cols[x]), x))
            pivot = self.rows.pop(i)
            self.lift.append((j, pivot))
            tape.append([i, j])
            self.cost += len(pivot)
            for k in pivot:
                self.cols[k].remove(i)
                touch(k)
            for r in sorted(self.cols.pop(j)):
                old = self.rows[r]
                if len(pivot) == 1:
                    new = old.copy()
                    del new[j]
                    self.cost += 1  # a logical deletion, as in singleton peeling
                else:
                    new, bill = cancel(old, pivot, j)
                    self.cost += bill+len(pivot)
                    for k in pivot:
                        if k == j:
                            continue
                        if k in old and k not in new:
                            self.cols[k].remove(r)
                            touch(k)
                        elif k not in old and k in new:
                            self.cols[k].add(r)
                if new:
                    self.rows[r] = new
                    consider(r)
                else:
                    del self.rows[r]
        return tape, self.cost-before

    def finish(self):
        """Find a dependency in the residual and reconstruct all original coefficients."""
        matrix = {j: {(i,): self.rows[i][j] for i in ids} for j, ids in self.cols.items()}
        answer, work = sparse(matrix, sorted(matrix))
        work += sum(map(len, matrix.values()))
        if not answer:
            return [], work
        values = {j: Fraction(v) for j, v in answer.items()}
        for j, pivot in reversed(self.lift):
            rest = sum((a*values.get(k, 0) for k, a in pivot.items() if k != j), Fraction())
            work += len(pivot)
            if rest:
                values[j] = -rest/pivot[j]
        scale = lcm(*(x.denominator for x in values.values()))
        coeff = {j: int(v*scale) for j, v in values.items()}
        g = gcd(*coeff.values())
        if coeff[min(coeff)] < 0:
            g = -g
        poly = {self.terms[j]: v//g for j, v in coeff.items()}
        derivative, verify = columns(self.field, tuple(poly))
        total = {}
        for v, col in zip(poly.values(), derivative):
            for e, a in col.items():
                add(total, e, a*v)
                verify += 1
        require(not total, 'failed final verification')
        return encode(poly), work + 3*len(coeff) + verify


def trace(program, system):
    node = system.clone()
    tapes = []
    for op in program:
        tape, _ = node.sweep(op)
        tapes.append(tape)
    answer, terminal = node.finish()
    return dict(answer=answer, work=node.cost+terminal, tapes=tapes)
