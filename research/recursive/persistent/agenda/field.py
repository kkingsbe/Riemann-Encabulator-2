"""Generate axioms and observations. The investigator receives only data."""
from itertools import combinations
from random import Random
from ..library import require, digest

PRACTICE = (11, 16)


def theory(key, family='pairs'):
    r = Random(key)
    points = [(i, j) for i in range(-2, 3) for j in range(-2, 3) if (i, j) != (0, 0)]
    require(family in ('pairs', 'mixed'), 'unknown family')
    base = r.sample(list(combinations(points, 2)), 5 if family == 'pairs' else 3)
    while len(base) < 5:
        ternary = tuple(sorted(r.sample(points, 3)))
        if not any(set(rule) <= set(ternary) for rule in base):
            base.append(ternary)
    return [[list(pt) for pt in rule] for rule in sorted(base)]


def boards(key, shape):
    n, count = shape
    rng = Random(key)
    values = []
    while len(values) < count:
        p = rng.choice((9, 12, 15, 18))
        seed = sum(1 << j for j in range(n*n) if rng.randrange(100) < p)
        if seed and seed not in values:
            values.append(seed)
    return dict(size=n, seeds=values)


def practice(root, family='pairs'):
    return dict(axioms=theory(digest([root, 'rules']), family),
                boards=boards(digest([root, 'observations']), PRACTICE))


class Field:
    """Disjoint periodic boards packed into one integer for practice simulations."""
    def __init__(self, data):
        n, seeds = data['size'], data['seeds']
        self.n = n
        span = n*n
        require(all(type(s) is int and 0 < s < 1 << span for s in seeds), 'bad board')
        self.initial = sum(s << (span*j) for j, s in enumerate(seeds))
        self.full = (1 << (span*len(seeds)))-1
        self.cross = {}
        for i in range(n):
            mask = ((1 << i)-1)*(self.full//((1 << n)-1))
            rows = ((1 << (n*i))-1)*(self.full//((1 << span)-1))
            self.cross[i] = mask, rows

    def shift(self, bits, x):
        n = self.n
        i, j = x[0] % n, x[1] % n
        if i:
            mask = self.cross[i][1]
            bits = ((bits ^ (bits & mask)) >> (i*n)) | ((bits & mask) << (n*(n-i)))
        if j:
            mask = self.cross[j][0]
            bits = ((bits ^ (bits & mask)) >> j) | ((bits & mask) << (n-j))
        return bits

    def layer(self, starts, book):
        positions = {p:self.shift(starts, p) for p in {p for rule in book for p in rule}}
        hits = []
        for rule in book:
            fired = self.full ^ starts
            for x in rule:
                fired &= positions[x]
            hits.append(fired)
        return hits

    def step(self, starts, book):
        for added in self.layer(starts, book):
            starts |= added
        return starts
