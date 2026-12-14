"""Development and held splits of Study 8G's ten-bit problem population."""
from collections import Counter
from functools import lru_cache
from random import Random

from ..codes.truth import REPS
from ..economy.domain import challenge, row
from ..scaling.policy import key, require
from ..selection.domain import transfer as ten
from ..selection.native import HERE as PREVIOUS
from ..selection.run import load


@lru_cache(None)
def original():
    d = PREVIOUS/'results'
    return ten(d/'transfer.json', load(d/'test.json')['generator'])


@lru_cache(None)
def strata():
    counts = Counter()
    for (r,t), entries in original()[1].items():
        counts[REPS[r]] += len(entries)
    order = sorted(counts, key=lambda f: (-counts[f],f))
    require(len(order)==25, 'family population')
    return [order[i:i+5] for i in range(0,len(order),5)]


def split(seed):
    rng = Random(seed)
    train, held = [], []
    for block in strata():
        shuffled = rng.sample(block, 5)
        train.extend(shuffled[:2])
        held.extend(shuffled[2:])
    return train, held


def draw(families, seed, size):
    pool = [z for (r,t), entries in original()[1].items() if REPS[r] in families for z in entries]
    return Random(seed).sample(pool, size)


def sweeps(pool, families, seed, count):
    return [challenge(pool, families, key(seed, i)) for i in range(count)]
