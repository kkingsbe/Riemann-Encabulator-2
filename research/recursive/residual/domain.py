"""Fresh width-eleven cross-products with one previously unseen six-bit premise."""
from collections import defaultdict
from functools import lru_cache
import json

from ..codes.truth import REPS, verify
from ..economy.native import HERE as ECONOMY
from ..routing.catalogue import lemmas, substitute
from ..scaling.bank import GATES
from ..scaling.native import scan
from ..scaling.policy import digest, require
from .development import original


def old_laws():
    return [law for law in original()[0] if law[0]==6]


def exclude():
    prior = json.loads((ECONOMY/'results/transfer.json').read_bytes())['laws']
    return {f for k,f,_,_ in old_laws()+prior}


def cross(laws, cut):
    incoming = defaultdict(list)
    for j,(_,g,s,t) in enumerate(laws):
        incoming[s,j>=cut].append(j)
    pool = defaultdict(list)
    for i,(_,f,r,s) in enumerate(laws):
        for j in incoming[s,i<cut]:
            t = laws[j][3]
            if REPS[r]!=REPS[t]:
                pool[r,t].append((i,j))
    return dict(sorted(pool.items()))


def generate():
    roots = sorted({f for k,f,_,_ in lemmas() if k==5})
    parents = {}
    banned = exclude()
    for f in roots:
        for slot in range(5):
            for gate in GATES:
                h = substitute(f,slot,6,gate)
                if h not in banned:
                    parents.setdefault(h,(f,slot,gate))
    fresh = sorted((6,f,r,t) for f,r,t in scan(6, sorted(parents)) if verify(6,f,r,t))
    old = old_laws()
    laws = old+fresh
    pool = cross(laws,len(old))
    require(pool, 'empty transfer population')
    return dict(roots=len(roots), tables=len(parents), cut=len(old), laws=laws,
                recipes=[parents[f] for k,f,r,t in fresh],
                statements=[[r,t,len(v)] for (r,t),v in pool.items()])


@lru_cache(None)
def transfer(path, checksum):
    data = json.loads(path.read_bytes())
    require(digest(data)==checksum, 'transfer drift')
    return data['laws'],cross(data['laws'],data['cut'])


def check_premises(data):
    cut = data['cut']
    laws = data['laws']
    require(laws[:cut]==old_laws(), 'old premises')
    roots = {f for k,f,_,_ in lemmas() if k==5}
    banned = exclude()
    for k,f,r,t in laws:
        require(k==6 and verify(k,f,r,t), 'invalid premise')
    for (_,f,_,_), (g,pos,gate) in zip(laws[cut:],data['recipes'],strict=True):
        require(f not in banned and g in roots and 0<=pos<5 and gate in GATES, 'old or invalid recipe')
        result = 0
        for x in range(64):
            word = format(x,'06b')
            j = 4-pos
            b = str(gate >> int(word[j:j+2],2) & 1)
            y = int(word[:j]+b+word[j+2:],2)
            result |= (g >> y & 1)<<x
        require(f==result, 'substitution')
    pool = cross(laws,cut)
    require(data['statements']==[[r,t,len(v)] for (r,t),v in pool.items()], 'statements')
