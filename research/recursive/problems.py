"""Independent problem generators and a verifier for rank-preserving test sets."""
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations, product
from random import Random
import json

from panel import HERE, difference, critical, rank


@dataclass(frozen=True)
class Task:
    domain: str
    labels: tuple
    cost: tuple
    # For each scenario, the i-th row is the constraint contributed by test i.
    matrices: tuple
    goal: tuple


def check(task, picks):
    if any(type(x) != int or not 0 <= x < len(task.cost) for x in picks):
        raise ValueError('invalid test index')
    if len(set(picks)) != len(picks):
        raise ValueError('duplicate test')
    for m, r in zip(task.matrices, task.goal, strict=True):
        if rank(m[i] for i in picks) != r:
            raise ValueError('incomplete panel')
    return sum(task.cost[i] for i in picks)


def orbit(k):
    # Reflection and simultaneous exchange of the two symbols.
    rev = sum(((k >> int(f'{i:03b}'[::-1], 2)) & 1) << i for i in range(8))
    return min(k, rev, 255-int(f'{k:08b}'[::-1],2), 255-int(f'{rev:08b}'[::-1],2))


@lru_cache(None)
def rings():
    return tuple(s for n in (4,8,12) for s in map(''.join, product('01',repeat=n))
                 if critical(s) and min(s[i:]+s[:i] for i in range(n))==s)


@lru_cache(None)
def ca_row(rule, word):
    return tuple(difference(rule,word))


@lru_cache(None)
def ca_ranks():
    # Fixed upstream ranks. Independently re-derived in panel.py.
    data = json.loads((HERE/'../accumulation/ca/classes.json').read_text())
    return {t['rule']: t['full'] for t in data if t['r']==4}


def automata(rng, train):
    candidates = [k for k in range(256) if (orbit(k)%3!=0)==train and ca_ranks()[k]]
    rules = rng.sample(candidates, 8)
    goal = tuple(ca_ranks()[k] for k in rules)
    for _ in range(100):
        group = tuple(rng.sample(rings()[:22],12)+rng.sample(rings()[22:],16))
        matrices = tuple(tuple(ca_row(k,s) for s in group) for k in rules)
        if tuple(map(rank,matrices))==goal:
            return Task('ca',group,tuple(map(len,group)),matrices,goal)
    raise ValueError('failed to span the unrestricted problem')


def polynomial(rng):
    # Coefficients of x,y,x²,xy,y². The Lie derivative along (p,q) is
    # [p,q,2xp,yp+xq,2yq] dot coefficients, a polynomial of degree at most 3.
    points = list(product(range(-3,4),repeat=2))
    grid = list(product(range(4),repeat=2))  # 4x4 is unisolvent through degree 3.
    fields = []
    for i in range(8):
        if i%2:
            # Hamiltonian vector field of a quadratic (nontrivial first integral).
            a,b,c,d,e = (rng.randint(-3,3) for _ in range(5))
            fields.append(((b,d,2*e,0,0,0),(-a,-2*c,-d,0,0,0)))
        else:
            fields.append(tuple(tuple(rng.randint(-2,2) for _ in range(6)) for _ in range(2)))

    def matrix(f, pts):
        def row(x,y):
            h = (1,x,y,x*x,x*y,y*y)
            p,q = (sum(a*b for a,b in zip(c,h)) for c in f)
            return (p,q,2*x*p,y*p+x*q,2*y*q)
        return tuple(row(x,y) for x,y in pts)

    goal = tuple(rank(matrix(f,grid)) for f in fields)
    for _ in range(100):
        probes = tuple(rng.sample(points,18))
        matrices = tuple(matrix(f,probes) for f in fields)
        if tuple(map(rank,matrices))==goal:
            cost = tuple(1+abs(x)+abs(y) for x,y in probes)
            return Task('ode',probes,cost,matrices,goal)
    raise ValueError('deficient interpolation pool')


def network(rng):
    # Select paid edges once. Preserve connectivity under every failure mask.
    n = rng.randint(6,9)
    edges = tuple(rng.sample(list(combinations(range(n),2)), min(24,n*(n-1)//2)))
    cost = tuple(rng.randint(1,8) for _ in edges)
    incidence = [tuple(int(i==a)-int(i==b) for i in range(n)) for a,b in edges]
    matrices = []
    for _ in range(8):
        for attempt in range(100):
            m = tuple(row if rng.random()>.24 else (0,)*n for row in incidence)
            if rank(m)==n-1:
                matrices.append(m)
                break
        else:
            raise ValueError('disconnected edge pool')
    return Task('graph',edges,cost,tuple(matrices),(n-1,)*len(matrices))


def generate(domain,seed,train=False):
    rng = Random(seed)
    if domain=='ca':
        return automata(rng,train)
    if domain=='graph':
        return network(rng)
    if domain=='ode':
        return polynomial(rng)
    raise ValueError(domain)
