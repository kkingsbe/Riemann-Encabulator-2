"""Search for a small, certified rejection program using failures at widths 6 and 7."""
from functools import lru_cache
from itertools import combinations

from ..codes.truth import REPS
from ..routing.catalogue import joins, lemmas
from ..scaling.policy import digest, require
from ..structural.checker import query
from .domain import statements

# Low and high bits anchor the pattern, all interior subsets are available.
MASKS = tuple(range(1, 32, 2))
LITERALS = tuple((mode, m) for mode in ('output', 'endpoint') for m in MASKS)
PROGRAMS = tuple(p for n in range(3) for p in combinations(range(len(LITERALS)), n))
HAND = (LITERALS.index(('output', 15)),)


@lru_cache(None)
def windows(p, f, size):
    """Outputs of a single shorter map on every word of p+size-1 bits."""
    return tuple(sum((f >> (x >> j & ((1 << p)-1)) & 1) << j for j in range(size))
                 for x in range(1 << (p+size-1)))


@lru_cache(None)
def mirror(m):
    return int(bin(m)[2:][::-1], 2)


@lru_cache(None)
def support(p, f, m):
    d = m.bit_length()
    words = windows(p, f, d)
    any_word, lo, hi = set(), set(), set()
    for x, word in enumerate(words):
        any_word.add(word & m)
        if words[x ^ 1] != word:
            lo.add(word & m)
        if words[x ^ (len(words)//2)] != word:
            hi.add(word & mirror(m))
    return any_word, lo, hi


@lru_cache(None)
def targets(q, g):
    triples = [0]*8
    for x, value in enumerate(windows(q, g, 3)):
        triples[value] |= 1 << x
    return tuple(triples)


@lru_cache(None)
def sensitive(q, g, m):
    d = m.bit_length()
    lo = hi = 0
    for w in range(1 << q):
        bit = g >> w & 1
        if bit != (g >> (w ^ 1) & 1):
            lo |= 1 << (w & m)
        if bit != (g >> (w ^ (1 << (q-1))) & 1):
            hi |= 1 << ((w >> (q-d)) & mirror(m))
    return lo, hi


@lru_cache(None)
def signatures(p, f, q, m):
    d = m.bit_length()
    available, lo, hi = support(p, f, m)
    possible = 0
    for word in range(1 << (q+2)):
        if all((word >> offset & m) in available for offset in range(q+3-d)):
            possible |= 1 << word
    return possible, sum(1 << w for w in lo), sum(1 << w for w in hi)


@lru_cache(None)
def predictions(i, j):
    """A 10-bit conclusion for each literal. Bits 0..7 are triples, 8..9 endpoints."""
    p, f, _, s = lemmas()[i]
    q, g, u, _ = lemmas()[j]
    require(s == u, 'invalid join')
    outputs, ends = [], []
    for m in MASKS:
        possible, lo, hi = signatures(p, f, q, m)
        outputs.append(sum(1 << t for t, pre in enumerate(targets(q, g)) if not pre & possible))
        if m.bit_length() > q:
            ends.append(0)
            continue
        right, left = sensitive(q, g, m)
        ends.append(256*int(not lo & right)+512*int(not hi & left))
    return tuple(outputs+ends)


@lru_cache(None)
def evidence(family):
    rows, masks = [], [0]*len(LITERALS)
    failures = 0
    for k, panel in ((6, 'main'), (7, 'wide')):
        for pair in statements(panel):
            if REPS[pair[0]] != family:
                continue
            for recipe in joins(k, *pair):
                cost, plus, minus, triples, edges = query(k, pair, recipe)[0]
                actual = triples | (edges << 8)
                require(plus == minus == 0 and bool(actual) == bool(cost), 'composition')
                reasons = predictions(*recipe)
                for n, mask in enumerate(reasons):
                    require(mask & ~actual == 0, 'false certificate')
                    if mask:
                        masks[n] |= 1 << len(rows)
                failures += int(bool(actual))
                rows.append([k, pair, recipe, actual, reasons])
    return len(rows), failures, tuple(masks), digest(rows)


def induce(families):
    bits = [0]*len(LITERALS)
    count = failed = 0
    census = []
    for family in families:
        n, f, masks, signature = evidence(family)
        bits = [(x << n) | y for x, y in zip(bits, masks)]
        count += n
        failed += f
        census.append(signature)
    # Distinct certified failures covered. Ties prefer a smaller program,
    # fewer projected bits and shorter spans, then the catalogue order.
    coverage = []
    for program in PROGRAMS:
        found = 0
        for n in program:
            found |= bits[n]
        coverage.append(found.bit_count())

    def objective(i):
        masks = [LITERALS[n][1] for n in PROGRAMS[i]]
        return (-coverage[i], len(masks), sum(m.bit_count() for m in masks),
                sum(m.bit_length() for m in masks), i)

    best = min(range(len(PROGRAMS)), key=objective)
    return dict(program=list(PROGRAMS[best]), count=count, failed=failed, covered=coverage[best],
                census=census, coverage=coverage, single=[x.bit_count() for x in bits])


def budget():
    """Logical upper bounds for a common, eager compilation of all literal signatures."""
    maps = set(row[:2] for row in lemmas())
    lookups = space = projected = 0
    for p, _ in maps:
        # Extensional window arrays, 3 projection supports and preimage masks.
        for d in range(1, 6):
            n = 1 << (p+d-1)
            lookups += d*n
            space += n
        space += 8*16
        for m in MASKS:
            d = m.bit_length()
            projected += 3*(1 << (p+d-1))
            space += 3*4
            if p >= d:
                lookups += 3*(1 << p)
                space += 2*4
            for q in range(2, 6):
                projected += max(0, q+3-d)*(1 << (q+2))
                space += 16+4+4
    return dict(maps=len(maps), table_reads=lookups, projected_words=projected,
                packed_bytes=space, intersections_per_join=10*len(MASKS),
                literals=len(LITERALS), programs=len(PROGRAMS))
