"""Deterministic, interleaved public fields. Only the case reaches the scheduler."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

from ..engine import sources as engine_sources
from ..library import digest, require
from ..reductions.environment import old_supports, position, sources as previous
from ...loop3.bank import canonical, panel_data, template
from ...loop3.domain import certificate, verify_answer
from .archive import SUMMARY

HERE = Path(__file__).resolve().parent
ROUNDS = 6
SIZE = 40


def sources():
    names = ['__init__.py', 'engine.py', 'scheduler.py', 'pivots.py', 'kernel.py',
             'archive.py', 'environment.py', '../reductions/study.py']
    names.extend('../reductions/'+k for k in previous())
    names.extend('../'+k for k in engine_sources())
    names.extend('../reductions/results/'+k for k in
                 ('summary.json', 'operations.json', 'proofs.json.gz'))
    return {k: sha256((HERE/k).read_bytes()).hexdigest() for k in names}


@lru_cache(None)
def excluded():
    seed = SUMMARY['draw']['public']
    return old_supports() | {canonical(template(seed, position(seed, i), j))
                             for i in range(1, 17) for j in range(4)}


@lru_cache(None)
def ordinal(seed, i):
    p = 1 if i == 1 else ordinal(seed, i-1)+1
    while any(canonical(template(seed, p, j)) in excluded() for j in range(4)):
        p += 1
    return p


@lru_cache(4)
def block(seed, offset):
    return tuple(e for i in range(offset+1, offset+ROUNDS+1)
                 for e in panel_data(seed, ordinal(seed, i)))


def window(seed, generation, order='mixed'):
    require(order in ('mixed', 'clustered') and generation > 0, 'unknown order or generation')
    start = (generation-1) % ROUNDS
    def rank(e):
        tag = [seed, 'order', e['panel'], e['family']]
        return (digest(tag) if order == 'clustered' else '', digest(tag+[e['slot']]))
    data = sorted(block(seed, generation-1-start), key=rank)
    return data[start*SIZE:(start+1)*SIZE]


@lru_cache(1024)
def proof(field, degree):
    return certificate(dict(field=[[list(t) for t in f] for f in field], degree=degree))


def check(case, result):
    cert = proof(tuple(tuple(map(tuple, f)) for f in case['field']), case['degree'])
    verify_answer(cert, result)
    return cert[2]
