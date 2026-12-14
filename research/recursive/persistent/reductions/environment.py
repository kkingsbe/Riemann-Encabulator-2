"""Keep the prior public residuals for development and draw disjoint additional panels."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import gzip
import json

from ..library import digest, require
from ...loop3.bank import canonical, panel_data, template
from ...loop3.domain import HERE as PREVIOUS, sources as previous_sources
from .solver import prepare

HERE = Path(__file__).resolve().parent
DATA = PREVIOUS/'results'
OLD_SEED = json.loads((DATA/'seed.json').read_bytes())['public']


def sources():
    files = ['__init__.py', 'engine.py', 'environment.py', 'solver.py', 'miner.py',
             'synthesis.py', 'checker.py', 'rules.py', 'policy.json']
    files.extend('../../loop3/'+name for name in previous_sources())
    files.extend('../../loop3/results/'+name for name in ('seed.json', 'pilot.json', 'proofs.json.gz'))
    return {name: sha256((HERE/name).read_bytes()).hexdigest() for name in files}


@lru_cache(None)
def old_supports():
    return {canonical(template(OLD_SEED, i, j)) for i in range(1, 17) for j in range(4)}


@lru_cache(None)
def position(seed, ordinal):
    require(ordinal > 0, 'public panel number')
    # Only look at previous template supports, never sample their fields here.
    p = 1
    for i in range(1, ordinal):
        p = position(seed, i)+1
    while any(canonical(template(seed, p, j)) in old_supports() for j in range(4)):
        p += 1
    return p


def fresh(seed, ordinal):
    return panel_data(seed, position(seed, ordinal))


@lru_cache(1)
def historical():
    archive = json.loads(gzip.decompress((DATA/'proofs.json.gz').read_bytes()))
    require(digest(archive) == json.loads((DATA/'pilot.json').read_bytes())['evidence'],
            'prior evidence drift')
    rows = {}
    for group in archive:
        for item in group:
            if item['row']['residual']['rows']:
                e = item['entry']
                node, _ = prepare(e['case'])
                require(len(node.rows) == item['row']['residual']['rows'], 'residual drift')
                rows[f"old/{e['panel']}/{e['family']}/{e['slot']}"] = node.rows
    require(len(rows) == 215, 'prior residual count')
    return rows


@lru_cache(16)
def training(index, seed):
    rows = historical().copy()
    setup = 0
    for entry in fresh(seed, 2*index-1):
        s, _ = prepare(entry['case'])
        setup += s.cost
        if s.rows:
            rows[f"new/{index}/{entry['family']}/{entry['slot']}"] = s.rows
    return rows, setup


class Residuals:
    def __init__(self):
        self.version = digest(sources())

    def observe(self, index, seed):
        rows, price = training(index, seed)
        return dict(generation=index, matrices=len(rows), setup=price, digest=digest(rows))
