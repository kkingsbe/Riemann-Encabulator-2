"""Unchanged 8B tasks and an independent grammar with two disjoint gate slots."""
from functools import lru_cache
from itertools import combinations, product
import json
from pathlib import Path
from random import Random

from ..codes.truth import REPS
from ..ranking.proposals import menu
from ..routing.catalogue import apply, index
from ..routing.policy import bank, ordered
from ..scaling.bank import GATES
from ..scaling.policy import key, require

HERE = Path(__file__).resolve().parent
DOUBLE = tuple((a, b, g, h) for a, b in combinations(range(5), 2)
               for g, h in product(GATES, repeat=2))


@lru_cache(None)
def indices(a, b, g, h):
    """Map each seven-bit word to its five input bits, counting from the right."""
    out = []
    for x in range(128):
        lo = x % (1 << a)
        left = ((h >> ((x >> (b+1)) & 3)) & 1) << b
        right = ((g >> ((x >> a) & 3)) & 1) << a
        mid = ((x >> (a+2)) % (1 << (b-a-1))) << (a+1)
        hi = (x >> (b+3)) << (b+1)
        out.append(lo | right | mid | left | hi)
    return tuple(out)


@lru_cache(60000)
def double(f, a, b, g, h):
    require(f in index()[2] and 0 <= a < b < 5 and g in GATES and h in GATES, 'bad double gate')
    return sum(((f >> y) & 1) << i for i, y in enumerate(indices(a, b, g, h)))


def materialize(k, pair, recipe):
    if len(recipe) == 5:
        require(k == 7, 'double width')
        return double(*recipe)
    return apply(k, *pair, recipe)


@lru_cache(None)
def statements(panel):
    if panel == 'double':
        return tuple(map(tuple, json.loads((HERE/'double.json').read_bytes())))
    require(panel in ('main', 'wide'), 'unknown panel')
    return tuple(bank()[6 if panel == 'main' else 7])


def held_pairs(panel, held):
    known = {REPS[r] for r, _ in statements('main')}
    return [p for p in statements(panel) if REPS[p[0]] in held or REPS[p[0]] not in known]


@lru_cache(None)
def grid(v):
    grid = list(DOUBLE)
    Random(key('double-gate', v)).shuffle(grid)
    return grid


@lru_cache(None)
def candidates(panel, pair, v):
    if panel != 'double':
        return menu(6 if panel == 'main' else 7, pair, v)
    fs = ordered(*pair, v % 4)
    stride = 1 if v < 4 else 5
    return tuple((fs[i % stride], *grid(v)[i//stride]) for i in range(25))
