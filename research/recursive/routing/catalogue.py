"""Public lemmas and executable constructors, independent of the challenge labels."""
from collections import defaultdict
from functools import lru_cache
import gzip
import json
from pathlib import Path

from ..codes.truth import valid, verify
from ..library.tools import compose
from ..scaling.bank import CATALOGUE, gates
from ..scaling.policy import require

HERE = Path(__file__).resolve().parent
SHAPES = {k: tuple(gates(k-4)) for k in (6, 7)}


@lru_cache(200000)
def substitute(f, slot, width, gate):
    """Expand one of the five inputs using an adjacent two- or three-bit gate."""
    n = width-4
    h = 0
    for x in range(1 << width):
        bit = gate >> ((x >> slot) % (1 << n)) & 1
        y = ((x >> (slot+n)) << (slot+1)) | (bit << slot) | (x % (1 << slot))
        h |= ((f >> y) & 1) << x
    return h


@lru_cache(None)
def lemmas():
    with gzip.open(CATALOGUE) as f:
        small = json.load(f)['catalogue']
    five = json.loads((HERE/'five.json').read_bytes())
    rows = [tuple(row) for row in small] + [(5, *entry[:3]) for entry in five]
    for row in rows:
        verify(*row)
    return rows


@lru_cache(None)
def index():
    by_source, by_target = defaultdict(list), defaultdict(list)
    parents = defaultdict(set)
    for i, (k, f, r, t) in enumerate(lemmas()):
        by_source[r].append(i)
        by_target[t].append(i)
        if k == 5:
            parents[f].add((r, t))
    return by_source, by_target, parents


@lru_cache(None)
def joins(k, r, t):
    """Use lower-width claims only. Never ask whether the composite is valid."""
    src, dst, _ = index()
    rows = lemmas()
    return tuple((i, j) for i in src.get(r, ()) for j in dst.get(t, ())
                 if rows[i][3] == rows[j][2] and rows[i][0]+rows[j][0] == k+1)


@lru_cache(None)
def composed(i, j):
    a, b = lemmas()[i], lemmas()[j]
    return compose(a, b)[1]


def apply(k, r, t, recipe):
    if len(recipe) == 2:
        i, j = recipe
        require((i, j) in joins(k, r, t), 'unmatched composition')
        return composed(i, j)
    f, slot, gate = recipe
    require(valid(5, f) and 0 <= slot < 5 and gate in SHAPES[k], 'unknown gate recipe')
    return substitute(f, slot, k, gate)


def read_bank():
    return {int(k): [tuple(p) for p in v] for k, v in json.loads((HERE/'bank.json').read_bytes()).items()}
