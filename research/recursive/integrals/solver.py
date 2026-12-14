"""Exact column elimination with an optional certified singleton-row reduction."""
from collections import defaultdict, deque
from math import gcd

from .fields import add, decode, encode, monomials, require


def columns(field, terms):
    """Columns of I -> grad(I).f in the nonconstant monomial basis."""
    out, cost = [], 0
    for a in terms:
        col = {}
        for i, f in enumerate(field):
            if a[i]:
                for b, c in f.items():
                    e = (a[0]+b[0]-(i == 0), a[1]+b[1]-(i == 1), a[2]+b[2]-(i == 2))
                    add(col, e, a[i]*c)
                    cost += 1
        out.append(col)
    return out, cost


def quotient(d, known):
    """Fix the x^j coordinates to zero modulo powers of a known linear J."""
    if known:
        require(known.get((1, 0, 0)) and all(sum(a) == 1 for a in known), 'linear premise')
    return tuple(a for a in monomials(d) if not (known and a[1:] == (0, 0)))


def peel(matrix):
    """Each singleton row forces its remaining unknown to zero."""
    rows = defaultdict(set)
    work = 0
    for j, col in enumerate(matrix):
        for i in col:
            rows[i].add(j)
            work += 1
    todo = deque(r for r in rows if len(rows[r]) == 1)
    removed = set()
    while todo:
        row = rows[todo.popleft()]
        work += 1
        if not row:
            continue
        j, = row
        removed.add(j)
        for i in matrix[j]:
            rows[i].remove(j)
            work += 1
            if len(rows[i]) == 1:
                todo.append(i)
    return [j for j in range(len(matrix)) if j not in removed], work


def primitive(v):
    div = gcd(*v.values())
    if div > 1:
        for i in v:
            v[i] //= div


def sparse(matrix, active):
    """Fraction-free dependency search. Track the combination with each column."""
    pivots, work = {}, 0
    for j in active:
        v = dict(matrix[j])
        v[j] = 1  # provenance keys are integers, output coordinates are tuples
        work += len(v)
        while True:
            p = min((a for a in v if type(a) is tuple), default=None)
            work += len(v)
            if p is None:
                return v, work
            if p not in pivots:
                pivots[p] = v
                break
            w = pivots[p]
            g = gcd(v[p], w[p])
            x, y = w[p]//g, v[p]//g
            work += len(v)+len(w)
            for a in v:
                v[a] *= x
            for a, c in w.items():
                add(v, a, -y*c)
            work += 2*len(v)
            primitive(v)
    return None, work


def dense(matrix):
    rows = sorted(set().union(*matrix))
    labels = {a: i for i, a in enumerate(rows)}
    n, m = len(rows), len(matrix)
    pivots, work = {}, n*m
    for j, col in enumerate(matrix):
        v = [0]*(n+m)
        for a, c in col.items():
            v[labels[a]] = c
        v[n+j] = 1
        work += n+m
        for p in range(n):
            work += 1
            if not v[p]:
                continue
            if p not in pivots:
                pivots[p] = v
                break
            w = pivots[p]
            g = gcd(v[p], w[p])
            x, y = w[p]//g, v[p]//g
            v = [x*a-y*b for a, b in zip(v, w)]
            div = gcd(*v)
            if div > 1:
                v = [a//div for a in v]
            work += 4*(n+m)
        else:
            return {i: c for i, c in enumerate(v[n:]) if c}, work
    return None, work


def inputs(case):
    field = [decode(p) for p in case['field']]
    require(len(field) == 3 and any(field), 'three-dimensional nonzero field')
    known = decode(case['known'])
    if known:
        cols, _ = columns(field, tuple(known))
        total = {}
        for c, col in zip(known.values(), cols):
            for e, a in col.items():
                add(total, e, c*a)
        require(not total, 'invalid premise')
    return field, quotient(case['degree'], known)


def solve(field, terms, method):
    require(method in ('dense', 'sparse', 'peel'), 'unknown solver')
    matrix, setup = columns(field, terms)
    reduction = 0
    active = list(range(len(terms)))
    if method == 'peel':
        active, reduction = peel(matrix)
    coeff, elimination = dense(matrix) if method == 'dense' else sparse(matrix, active)
    answer, verify = [], 0
    if coeff:
        first = coeff[min(coeff)]
        poly = {terms[i]: v*(1 if first > 0 else -1) for i, v in coeff.items()}
        answer = encode(poly)
        checks, verify = columns(field, tuple(poly))
        total = {}
        for v, col in zip(poly.values(), checks):
            for e, c in col.items():
                add(total, e, v*c)
                verify += 1
        require(not total, 'failed identity')
    return dict(answer=answer, active=len(active), build=setup, reduce=reduction,
                eliminate=elimination, verify=verify,
                work=len(terms)+setup+reduction+elimination+verify)
