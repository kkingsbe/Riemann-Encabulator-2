"""Statements only. Assessment tapes are generated separately after training."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from random import Random

from ..library import digest, require
from ...codes.truth import REPS

HERE = Path(__file__).resolve().parent
OUT = HERE/'results'
ROUNDS = 8
TRIES = 96
TRAIN = 12
HELD = 10
RESTARTS = 2
CAP = 2_200_000
ARMS = ('A', 'B', 'C', 'D')


def sources():
    names = ['__init__.py', 'algebra.py', 'checker.py', 'environment.py', 'engine.py',
             'vm.cpp', 'vm.py', 'search.py', '../engine.py', '../library.py',
             '../../discovery/machine.cpp', '../../discovery/independent.py',
             '../../codes/truth.py', '../../scaling/bank.json']
    return {n: sha256((HERE/n).read_bytes()).hexdigest() for n in names}


def seed(*args):
    return int(digest(args)[:16], 16)


@lru_cache(1)
def bank():
    rows = json.loads((HERE/'../../scaling/bank.json').read_bytes())['4']
    pairs = sorted({(r, s) for r, s, _ in rows})
    return {family: [(r, s) for r, s in pairs if REPS[r] == family]
            for family in sorted({REPS[r] for r, s in pairs})}


def families(root):
    original = list(bank())
    Random(seed(root, 'split')).shuffle(original)
    require(len(original) >= HELD+TRAIN, 'too few independent families')
    return original[HELD:], original[:HELD]


def training(root, generation):
    rng = Random(seed(root, 'practice', generation))
    return [[*rng.choice(bank()[f]), rng.getrandbits(64), TRIES]
            for f in rng.sample(families(root)[0], TRAIN)]


def assessment(root, holdout):
    rng = Random(seed(root, holdout, 'audit'))
    rows = []
    for f in families(root)[1]:
        r, s = rng.choice(bank()[f])
        rows.extend([r, s, rng.getrandbits(64), TRIES] for _ in range(RESTARTS))
    return rows


def bill(programs, rows, results):
    # Common 16-slot machine plus a fixed 64-word local truth-table evaluation.
    # All four starters have no program. Charge separate verification of each hit.
    require(len(programs) == len(results) and all(r[3] == TRIES for r in rows), 'wrong block')
    return (len(programs)*len(rows)*(64*TRIES+16*(TRIES-4))+
            64*sum(len(r['hits']) for r in results))
