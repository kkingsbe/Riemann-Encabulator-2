"""Feedback for queried encodings. No candidate table is supplied to a model."""
from functools import lru_cache

from ..codes.truth import verify
from ..scaling.policy import require
from .domain import materialize


@lru_cache(None)
def columns(k, r):
    # For every output index store the bit set of input words sent to it.
    n = 1 << k
    mapping = [[0]*n for _ in range(4)]
    for x in range(4*n):
        y = sum((r >> (x >> i & 7) & 1) << i for i in range(k))
        for j, idx in enumerate((x >> 2, x >> 1 & (n-1), x & (n-1), y)):
            mapping[j][idx] |= 1 << x
    # Byte lookups for rapid evaluation. Only the source rule is compiled.
    out = []
    for indexes in mapping:
        lut = []
        for start in range(0, n, 8):
            chunk = [0]
            for mask in indexes[start:start+8]:
                chunk += [v | mask for v in chunk]
            lut.append(chunk)
        out.append(lut)
    return out


def feedback(k, r, t, f):
    n = 1 << k
    require(k in (6, 7) and 0 <= f < 1 << n and not f & 1, 'bad coordinate')
    wordmask = (1 << (4*n))-1
    parts = f.to_bytes(n//8, 'little')
    a, b, c, updated = [sum(tab[val] for tab, val in zip(lut, parts)) for lut in columns(k, r)]
    target = missing = 0
    for j in range(8):
        group = (a if j&4 else ~a) & (b if j&2 else ~b) & (c if j&1 else ~c) & wordmask
        if not group:
            missing |= 1 << j
        if t >> j & 1:
            target |= group
    edges = int(not ((f ^ (f >> 1)) & (((1 << n)-1)//3)))
    edges |= int(not ((f ^ (f >> (n//2))) & ((1 << (n//2))-1))) << 1
    wrong = target ^ updated
    plus = (wrong & updated).bit_count()
    minus = (wrong & target).bit_count()
    total = plus + minus + (missing.bit_count()+edges.bit_count())*(n//4)
    if not total:
        verify(k, f, r, t)
    return (total, plus, minus, missing, edges)


@lru_cache(100000)
def query(k, pair, recipe):
    table = materialize(k, pair, recipe)
    report = feedback(k, *pair, table)
    return report, table if report[0] == 0 else 0
