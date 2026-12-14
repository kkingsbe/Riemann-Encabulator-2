"""Disjoint public panels. Exclude both blocks touched by the earlier continuation."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

from ..library import digest, require
from ..scheduling.environment import (excluded as earlier, ordinal as old_ordinal,
                                      sources as previous)
from ..scheduling.study import OUT as OLD, read
from ...loop3.bank import canonical, panel_data, template

HERE = Path(__file__).resolve().parent
SIZE, ROUNDS = 40, 6


def sources():
    names = ['__init__.py', 'engine.py', 'environment.py', 'kernel.py', 'rules.py',
             'scheduler.py', 'opportunity.py', '../scheduling/study.py',
             '../scheduling/run.py', '../scheduling/results/summary.json',
             '../scheduling/results/proofs.json.gz']
    names.extend('../scheduling/'+k for k in previous())
    return {name: sha256((HERE/name).read_bytes()).hexdigest() for name in names}


@lru_cache(1)
def excluded():
    seed = read(OLD/'summary.json')['draw']['public']
    return earlier() | {canonical(template(seed, old_ordinal(seed, i), j))
                        for i in range(1, 13) for j in range(4)}


@lru_cache(None)
def ordinal(seed, i):
    pos = 1 if i == 1 else ordinal(seed, i-1)+1
    while any(canonical(template(seed, pos, j)) in excluded() for j in range(4)):
        pos += 1
    return pos


@lru_cache(4)
def block(seed, start):
    return tuple(e for j in range(start+1, start+ROUNDS+1)
                 for e in panel_data(seed, ordinal(seed, j)))


def window(seed, number, order='mixed'):
    require(order in ('mixed', 'clustered') and number > 0, 'bad stream')
    section = (number-1) % ROUNDS

    def key(e):
        tag = [seed, 'order', e['panel'], e['family']]
        return (digest(tag) if order == 'clustered' else '', digest(tag+[e['slot']]))

    items = sorted(block(seed, number-1-section), key=key)
    return items[SIZE*section:SIZE*(section+1)]
