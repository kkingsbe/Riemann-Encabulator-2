"""Width eight from the frozen shorter catalogue. No witness is read by the ranker."""
from functools import lru_cache
from itertools import product
import json
from pathlib import Path
from random import Random

from ..codes.truth import REPS, RULES
from ..routing.catalogue import joins, lemmas
from ..routing.policy import ordered
from ..scaling.bank import GATES
from ..scaling.policy import key, require
from ..structural.checker import query
from ..structural.domain import candidates, statements

HERE = Path(__file__).resolve().parent
RESERVE = (2, 10, 24)
WIDTH = dict(main=6, wide=7, double=7, held=8, transfer=8)


@lru_cache(None)
def earlier():
    pairs = {(r, t) for _, _, r, t in lemmas()}
    for p in ('main', 'wide', 'double'):
        pairs.update(statements(p))
    return frozenset(pairs)


@lru_cache(None)
def panels():
    return {p: tuple(map(tuple, rows)) for p, rows in json.loads((HERE/'bank.json').read_bytes()).items()}


def tasks(panel, held):
    if panel == 'transfer':
        return panels()[panel]
    if panel == 'held':
        return tuple(p for p in panels()[panel] if REPS[p[0]] in held)
    return tuple(p for p in statements(panel) if REPS[p[0]] in held or REPS[p[0]] in RESERVE)


def balanced(a, b, c):
    return sum((c >> (2*(a >> (x >> 2) & 1)+(b >> (x & 3) & 1)) & 1) << x for x in range(16))


@lru_cache(None)
def grid(v):
    gates = sorted({balanced(*gs) for gs in product(GATES, repeat=3)})
    options = list(product(range(5), gates))
    Random(key('balanced', v)).shuffle(options)
    return options


@lru_cache(10000)
def menu(panel, pair, v, tape=0):
    if WIDTH[panel] < 8:
        return candidates(panel, pair, v)
    links = list(joins(8, *pair))
    if v:
        Random(key('order', v, tape)).shuffle(links)
    parents = ordered(*pair, v % 4)
    stride = 1 if v < 4 else 5
    gates = [(parents[i % stride], *grid(v)[i//stride]) for i in range(25)]
    return tuple((links+gates)[:25])


@lru_cache(60000)
def construct(recipe):
    if len(recipe) == 2:
        i, j = recipe
        p, f, _, s = lemmas()[i]
        q, g, u, _ = lemmas()[j]
        require(p+q == 9 and s == u, 'incompatible join')
        def read(x):
            y = sum((f >> ((x >> pos) % (1 << p)) & 1) << pos for pos in range(q))
            return g >> y & 1
    else:
        f, slot, gate = recipe
        def read(x):
            z = gate >> ((x >> slot) & 15) & 1
            y = ((x >> (slot+4)) << (slot+1)) | (z << slot) | x % (1 << slot)
            return f >> y & 1
    return sum(read(x) << x for x in range(256))


@lru_cache(None)
def images(r):
    return tuple(sum((r >> (x >> j & 7) & 1) << j for j in range(8)) for x in range(1024))


def cost(pair, table):
    r, t = pair
    require(r in RULES and t in RULES and REPS[r] != REPS[t], 'invalid pair')
    require(0 <= table < 1 << 256 and not table & 1, 'normalization')
    bits = [(table >> i) & 1 for i in range(256)]
    outputs = set()
    errors = 0
    for x, y in enumerate(images(r)):
        triple = 4*bits[x >> 2]+2*bits[(x >> 1) & 255]+bits[x & 255]
        outputs.add(triple)
        errors += bits[y] != (t >> triple & 1)
    edges = sum(all(bits[x] == bits[x ^ d] for x in range(256)) for d in (1, 128))
    return errors + 64*(edges+8-len(outputs))


@lru_cache(100000)
def check(k, pair, recipe):
    if k < 8:
        report, proof = query(k, pair, recipe)
        return report[0], proof
    require(k == 8, 'bad width')
    if len(recipe) == 2:
        require(recipe in joins(8, *pair), 'wrong pair')
    table = construct(recipe)
    residual = cost(pair, table)
    if not residual:
        from .reference import verify
        verify(pair, table)
    return residual, 0 if residual else table
