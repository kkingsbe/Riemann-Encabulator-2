"""A small proof kernel. Store data, never executable code from a certificate."""
from dataclasses import dataclass
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from pathlib import Path
import struct

import numpy as np

from ..codes.truth import REPS, RULES, verify
from ..scaling.policy import canonical, digest, require

SCHEMA = 'binary-sliding-map-v1'
LEAF = 'exhaustive-local-v1'
JOIN = 'compose-identity-v1'
MAX_WIDTH = 16


@lru_cache(32)
def words(k):
    x = np.arange(1<<k,dtype=np.uint32)
    x.flags.writeable = False
    return x


def slide(table,k,x,length):
    out = np.zeros_like(x)
    for j in reversed(range(length)):
        out = (out<<1) | table[(x>>j) & ((1<<k)-1)]
    return out


def unpack(raw,k):
    return np.unpackbits(np.frombuffer(raw,dtype=np.uint8),bitorder='little')[:1<<k]


def check_shape(k,r,t,h):
    require(r in RULES and t in RULES and REPS[r]!=REPS[t], 'trivial or equivalent rules')
    require(len(h)==1<<k and h[0]==0,'normalization')
    require(np.any(h[::2]!=h[1::2]) and np.any(h[:len(h)//2]!=h[len(h)//2:]), 'inactive endpoint')
    triples = slide(h,k,words(k+2),3)
    require(np.all(np.bincount(triples,minlength=8)>0), 'missing output triple')


@dataclass(frozen=True)
class Claim:
    k: int
    r: int
    t: int
    table: bytes
    rule: str
    parents: tuple

    def body(self):
        return dict(schema=SCHEMA,k=self.k,r=self.r,t=self.t,table=self.table.hex(),
                    rule=self.rule,parents=list(self.parents))

    @property
    def id(self):
        return digest(self.body())

    def record(self):
        return dict(id=self.id,**self.body())


def exhaustive(claim):
    """Independent acceptance path for any depth. Include every local update."""
    k,r,t = claim.k,claim.r,claim.t
    require(2<=k<=MAX_WIDTH and len(claim.table)==((1<<k)+7)//8, 'width')
    h = unpack(claim.table,k)
    check_shape(k,r,t,h)
    x = words(k+2)
    left = h[slide(unpack(bytes([r]),3),3,x,k)]
    right = unpack(bytes([t]),3)[slide(h,k,x,3)]
    require(np.array_equal(left,right),'update identity')


class Library:
    """An append-only DAG with a fixed checker for each versioned rule."""
    def __init__(self):
        self._claims = {}

    def __len__(self):
        return len(self._claims)

    def __iter__(self):
        return iter(self._claims)

    def __getitem__(self, identifier):
        require(type(identifier) is str and identifier in self._claims,'missing premise')
        return self._claims[identifier]

    def _insert(self,node):
        key = node.id
        require(self._claims.setdefault(key,node)==node,'digest collision')
        return key

    def admit(self,k,f,r,t):
        require(all(type(x) is int for x in (k,f,r,t)) and 2<=k<=6,'base width or type')
        require(verify(k,f,r,t),'bad premise')
        raw = f.to_bytes(((1<<k)+7)//8,'little')
        return self._insert(Claim(k,r,t,raw,LEAF,()))

    def compose(self,left,right):
        a,b = self[left],self[right]
        require(a.t==b.r,'middle rule mismatch')
        k = a.k+b.k-1
        require(k<=MAX_WIDTH,'composition too wide')
        inner = slide(unpack(a.table,a.k),a.k,words(k),b.k)
        h = unpack(b.table,b.k)[inner]
        check_shape(k,a.r,b.t,h)
        table = np.packbits(h,bitorder='little').tobytes()
        return self._insert(Claim(k,a.r,b.t,table,JOIN,(left,right)))

    def ancestors(self,key):
        pending,seen = [key],set()
        while pending:
            item = pending.pop()
            if item not in seen:
                pending.extend(self[item].parents)
                seen.add(item)
        return [item for item in self if item in seen]

    def without(self,blocked):
        """Return a separate view excluding blocked proofs and every dependent."""
        banned = set(blocked)
        require(banned<=self._claims.keys(),'unknown intervention')
        other = Library()
        for key,node in self._claims.items():
            if key not in banned and all(p in other._claims for p in node.parents):
                other._insert(node)
        return other

    def save(self,path,only=None):
        keys = self if only is None else self.ancestors(only)
        h = sha256()
        with Path(path).open('xb') as raw, gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as f:
            for key in keys:
                line = canonical(self[key].record())
                h.update(line)
                f.write(line)
            f.write(canonical(dict(schema=SCHEMA,entries=len(keys),digest=h.hexdigest())))
        return h.hexdigest()

    @classmethod
    def load(cls,path,expected=None,full=False):
        lib = cls()
        h = sha256()
        with gzip.open(path,'rb') as f:
            for line in f:
                rec = json.loads(line)
                if 'entries' in rec:
                    require(line==canonical(dict(schema=SCHEMA,entries=len(lib),digest=h.hexdigest()))
                            and not f.read(1),'bad manifest')
                    require(expected is None or expected==h.hexdigest(),'unrecognized root')
                    return lib
                require(rec.get('id') not in lib._claims, 'duplicate certificate')
                if rec.get('rule')==LEAF:
                    key = lib.admit(rec['k'],int.from_bytes(bytes.fromhex(rec['table']),'little'),
                                    rec['r'],rec['t'])
                else:
                    require(rec.get('rule')==JOIN and len(rec['parents'])==2,'unknown inference')
                    key = lib.compose(*rec['parents'])
                require(line==canonical(lib[key].record()),'statement or certificate mismatch')
                if full:
                    exhaustive(lib[key])
                h.update(line)
        raise ValueError('missing manifest')

    def compile(self,ids):
        # Indices in this projection are local to its pinned SHA-256. The
        # deployment kernel checks each referenced leaf again before reuse.
        payload = bytearray()
        for key in ids:
            x = self[key]
            require(x.rule==LEAF and x.k in (5,6),'native premise type')
            payload.extend(struct.pack('<QQQQ',x.k,int.from_bytes(x.table,'little'),x.r,x.t))
        return bytes(payload)
