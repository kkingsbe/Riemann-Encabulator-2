"""Problem definition and common work ledger. No search or proof decisions."""
from collections import Counter
from random import Random

from ..library import digest, require

G = 6
MAX = 16
INF = 127  # greater than the span of any allowed input
STAGES = ((3, 7), (8, 9), (10, 11))
PAIRS = [(a, b) for a in range(1, G+1) for b in range(1, G+1)]
LIMIT = 12_000_000


class Cutoff(Exception):
    pass


class Meter:
    def __init__(self, limit=LIMIT):
        self.limit = limit
        self.parts = Counter()
        self.total = 0

    def pay(self, key, amount):
        if self.total + amount > self.limit:
            raise Cutoff
        self.parts[key] += amount
        self.total += amount


def problem(seed, family):
    """All translates of each (0, a, b) within the maximum possible span."""
    rng = Random(digest([seed, family]))
    base = {(d, 2*d) for d in range(1, G*MAX//2+1)}
    if family == 'offsets':
        while len(base) < G*MAX//2+3:
            b = rng.randrange(8, 22)
            base.add((rng.randrange(1, b), b))
    elif family == 'dilates':
        for b in rng.sample(range(8, 22), 2):
            a = rng.choice([x for x in range(1, b) if 2*x != b and (x, b) not in base])
            base.update((i*a, i*b) for i in range(1, G*MAX//b+1))
    else:
        raise ValueError('bad family')
    return [list(t) for t in sorted(base)]


def challenge(patterns, seed):
    rng = Random(seed)
    extra = {tuple(x) for x in patterns}
    while len(extra) == len(patterns):
        b = rng.randrange(9, 24)
        extra.add((rng.randrange(1, b), b))
    return [list(t) for t in sorted(extra)], sorted(rng.sample(range(7, 46), 3))


def validate(patterns, blocked):
    require(type(patterns) is list and patterns and
            all(type(p) is list and len(p) == 2 and all(type(x) is int for x in p)
                and 0 < p[0] < p[1] <= MAX*G for p in patterns) and
            patterns == [list(p) for p in sorted(set(map(tuple, patterns)))], 'bad offsets')
    require(all([d, 2*d] in patterns for d in range(1, G*MAX//2+1)), 'missing progression')
    require(len(set(blocked)) == len(blocked) and
            all(type(x) is int and 0 < x <= MAX*G for x in blocked), 'bad exclusions')
