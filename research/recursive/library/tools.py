"""Two ways to build a coordinate. Only composition implies an identity."""
from functools import lru_cache
import gzip
import json
from random import Random

from ..codes.truth import REPS, valid, verify
from ..scaling.bank import CATALOGUE, GATES, banks
from ..scaling.policy import require

RESERVED = (10, 24, 34, 42, 46, 76, 138)


@lru_cache(5000)
def expand(k, f):
    """Specialize the verified table to each possible adjacent gate and slot."""
    require(k in (4, 5) and valid(k, f), 'wrong input coordinate')
    words = []
    for slot in range(k):
        for gate in GATES:
            h = 0
            for x in range(1 << (k+1)):
                bit = (gate >> ((x >> slot) & 3)) & 1
                y = ((x >> (slot+2)) << (slot+1)) | (bit << slot) | (x & ((1 << slot)-1))
                h |= ((f >> y) & 1) << x
            words.append(h)
    return tuple(words)


def compose(a, b):
    k, f, r, s = a
    l, g, middle, t = b
    require(s == middle and k+l <= 8, 'incompatible maps')
    verify(*a)
    verify(*b)
    h = 0
    for x in range(1 << (k+l-1)):
        y = sum(((f >> ((x >> j) & ((1 << k)-1))) & 1) << j for j in range(l))
        h |= ((g >> y) & 1) << x
    return k+l-1, h, r, t


@lru_cache(None)
def chains(width):
    with gzip.open(CATALOGUE) as src:
        laws = list(map(tuple, json.load(src)['catalogue']))
    menu = []
    for a in laws:
        for b in laws:
            if a[3] != b[2] or a[0]+b[0] != width+1:
                continue
            result = compose(a, b)
            try:
                verify(*result)
                ok = True
            except ValueError:
                ok = False
            menu.append((a, b, result, ok))
    return menu


@lru_cache(None)
def transfer():
    composed = {c[2:] for _, _, c, ok in chains(6) if ok}
    original = {p for group in banks()[1][6].values() for p in group}
    require(sorted({REPS[r] for r, _ in composed}) == list(RESERVED), 'family drift')
    return sorted(composed - original)


def split(seed):
    families = sorted(set(banks()[1][6]) - set(RESERVED))
    rng = Random(seed)
    # Keep a compatible pair of source families for the composition control.
    core = [132, rng.choice([23, 77, 178, 232])]
    rest = sorted(set(families)-set(core))
    rng.shuffle(rest)
    families = core + rest
    return dict(dev=sorted(families[:10]), tune=sorted(families[10:15]),
                guard=sorted(families[15:20]), main=sorted(families[20:]))
