"""Known ten-bit inputs and new pairs of six-bit claims, independent of answer labels."""
from functools import lru_cache
from hashlib import sha256
import json

from ..codes.truth import REPS
from ..economy.domain import pairs_of_maps
from ..economy.native import HERE as ECONOMY
from ..residual.development import original
from ..scaling.policy import digest, require
from .graph import Library


@lru_cache(None)
def banks():
    laws,ten = original()
    prior = json.loads((ECONOMY/'results/transfer.json').read_bytes())
    excluded = {f for k,f,r,t in prior['laws']}
    active = [i for i,(k,f,r,t) in enumerate(laws) if k==6 and f not in excluded]
    pairs = pairs_of_maps([laws[i] for i in active],11)
    eleven = {z:[(active[i],active[j]) for i,j in entries] for z,entries in pairs.items()}
    require(len({REPS[r] for r,t in eleven})>=10,'narrow panel')
    return laws,dict(ten=ten,eleven=eleven)


def describe():
    laws,pools = banks()
    return dict(laws=digest(laws),panels={p:dict(statements=len(pool),joins=sum(map(len,pool.values())),
        families=len({REPS[r] for r,t in pool}),digest=digest(list(pool.items()))) for p,pool in pools.items()})


def build(path):
    laws,_ = banks()
    lib = Library()
    ids = [lib.admit(*args) for args in laws]
    manifest = lib.save(path/'premises.jsonl.gz')
    raw = lib.compile(ids)
    with (path/'parents.bin').open('xb') as f:
        f.write(raw)
    return dict(root=manifest,projection=sha256(raw).hexdigest(),nodes=len(lib),domain=describe())


def restore(path,record):
    lib = Library.load(path/'premises.jsonl.gz',record['root'])
    ids = list(lib)
    require([(c.k,int.from_bytes(c.table,'little'),c.r,c.t) for c in map(lib.__getitem__,ids)]
            == list(map(tuple,banks()[0])), 'wrong statement order')
    raw = lib.compile(ids)
    require(len(lib)==record['nodes'] and sha256(raw).hexdigest()==record['projection']
            and raw==(path/'parents.bin').read_bytes() and record['domain']==describe(), 'bank drift')
    return lib,ids
