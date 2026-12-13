"""Properties of shorter maps, gate geometry and already observed errors."""
from functools import lru_cache
from typing import NamedTuple

import numpy as np

from ..routing.catalogue import index, lemmas
from ..scaling.policy import key


class Shape(NamedTuple):
    density: int
    high: int
    symmetry: int
    increasing: int
    parity: int
    impact: tuple
    signed: tuple


@lru_cache(None)
def shape(k, f):
    n = 1 << k
    impact, signed = [], []
    increasing = True
    for j in range(k):
        delta = [(f >> (x | 1 << j) & 1)-(f >> x & 1) for x in range(n) if not x >> j & 1]
        increasing &= min(delta) >= 0
        impact.append(round(16*sum(map(abs, delta))/n))
        signed.append(round(16*sum(delta)/n))
    rev = sum((f >> int(format(x, f'0{k}b')[::-1], 2) & 1) << x for x in range(n))
    return Shape(round(8*f.bit_count()/n), 8*(f >> (n-1)), 8*int(rev == f),
                 8*int(increasing), 8*int(all(x == 8 for x in impact)),
                 tuple(impact), tuple(signed))


def properties(s):
    return [*s[:5], abs(2*s.density-8), s.impact[0], s.impact[-1],
            s.signed[0], s.signed[-1], max(s.impact), min(s.impact)]


def times(a, b):
    return round(a*b/8)


@lru_cache(120000)
def describe(k, pair, recipe):
    r, t = pair
    source, goal = shape(3, r), shape(3, t)
    if len(recipe) == 2:
        a, b = (lemmas()[i] for i in recipe)
        p, f = a[:2]
        gate = shape(*b[:2])
        slots, join = (), 8
        match, support = 8, 8
        middle = shape(3, a[3]).density
        gate_id = b[:2]
    else:
        f = recipe[0]
        p, join, middle = 5, 0, 0
        laws = index()[2][f]
        match = 8 if pair in laws else 4 if any(u == r for u, _ in laws) else 0
        support = min(8, 2*len(laws))
        if len(recipe) == 3:
            slots = recipe[1:2]
            gate_id = (k-4, recipe[2])
            gate = shape(*gate_id)
        else:
            slots, gate_id = recipe[1:3], recipe[3:]
            l, h = (shape(2, g) for g in gate_id)
            gate = Shape(*(round((x+y)/2) for x, y in zip(l[:5], h[:5])),
                         l.impact+h.impact, l.signed+h.signed)
    parent = shape(p, f)
    impacts = [parent.impact[j] for j in slots] or [0]
    influence = round(sum(impacts)/len(impacts))
    direction = round(sum(parent.signed[j] for j in slots)/len(impacts))
    lo, hi = 8*int(0 in slots), 8*int(p-1 in slots)
    edge = max(lo, hi)
    depth = 4*min((min(j, p-j-1) for j in slots), default=0)
    bias = 2*gate.density-8
    polar = 2*parent.density-8
    mode = [join, lo, hi, edge, depth, influence, direction,
            8*int(min(impacts) == 0), 8*int(influence == 8)]
    base = [8, match, support, middle, *mode, *properties(parent), *properties(gate),
            *properties(source), *properties(goal)]
    # Pair shorter-map properties with the proposed operation. These products
    # use no bits of the prospective longer encoding.
    context = [polar, parent.high, 2*goal.density-8, 2*source.density-8, influence,
               direction, match, edge, hi-lo, parent.impact[0]-parent.impact[-1]]
    base += [times(a, b) for a in context for b in
             (bias, abs(bias), gate.high, gate.increasing, gate.symmetry, join)]
    base += [times(a, b) for a in (polar, 2*source.density-8, 2*goal.density-8,
                                    source.impact[0]-source.impact[-1]) for b in mode]
    info = (join, (p, f), gate_id, slots, edge, bias, influence, match)
    return base, info


@lru_cache(5000)
def layout(k, pair, recipes):
    rows, meta = zip(*(describe(k, pair, recipe) for recipe in recipes))
    return np.array(rows, dtype=np.int16), meta


@lru_cache(None)
def tie(recipe):
    return key("recipe", recipe), recipe


@lru_cache(8000)
def canonical(items):
    # Stable resolution of score ties, independent of the incoming permutation.
    return tuple(sorted(items, key=tie))


@lru_cache(30000)
def relations(k, pair, recipes, previous):
    data = layout(k, pair, recipes)[1]
    kind, parent, gate, slots, edge, bias, influence, match = data[previous]
    rows = []
    for a, f, g, s, e, b, strength, exact in data:
        same_slot = int(bool(s) and s == slots)
        same_gate = int(g == gate and bool(s) == bool(slots))
        rows.append([8, a, 8*int(a == kind), 8*int(f == parent), 8*same_gate, 8*same_slot,
                     e, 8*int(e == edge), b, times(bias, b), abs(b-bias), strength,
                     strength-influence, exact-match, 8*int(bool(set(s) & set(slots))),
                     8*int(bool(s) and sum(s)+sum(slots) == 4*len(s) and len(s) == len(slots))])
    return np.array(rows, dtype=np.int16)


def evidence(k, report):
    score, positive, negative, missing, edges = report
    n = 1 << (k+2)
    band = sum(score > cut*n//256 for cut in (3, 7, 15, 31))
    return (8, 2*band, 8*int(band == 0), 8*int(band == 4),
            8*int(missing != 0), 8*int(edges != 0), 8*int(negative == 0),
            8*int(positive == 0), round(8*(positive-negative)/max(1, positive+negative)))
