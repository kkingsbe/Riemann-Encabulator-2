"""Program interpreter interface, clean-start tasks, and bounded algorithm search."""
import ctypes as ct
from functools import lru_cache
import json
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'codes'))
import learn as L
from truth import REPS, catalogue, scan, verify
from learn import canonical, digest, key

GUARDS=('always','coin','quarter','eighth','stalled','recent','late','never')
SOURCES=('best','other','elite','random')
OPS=('flip','sparse flip','replace','uniform crossover','intersect','union','xor','splice')


def assemble(*ops):
    if len(ops)>8:
        raise ValueError('at most 8 instructions')
    return int.from_bytes(bytes(ops+(224,)*(8-len(ops))),'little')


def describe(program):
    return [[GUARDS[x>>5],OPS[x&7],SOURCES[(x>>3)&3] if x&7 not in (0,1) else '']
            for x in program.to_bytes(8,'little')]


# Two crossover/mutation controls and a pure local search.
BASE=assemble(75,122,0,32)  # sometimes cross or reset, flip one, sometimes another
LOCAL=assemble(0)
HYBRID=assemble(43,0,64,122)
RANDOM=assemble(26)
ARMS=('recursive','frozen','local','random')


@lru_cache(None)
def native():
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'vm.so'
        subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O3','-fPIC',
                        '-shared',str(HERE/'machine.cpp'),'-o',str(path)],check=True)
        lib=ct.CDLL(str(path))
    u64=ct.c_uint64
    ptr=np.ctypeslib.ndpointer(dtype=np.uint64,flags='C_CONTIGUOUS')
    graph=np.ctypeslib.ndpointer(dtype=np.uint16,flags='C_CONTIGUOUS')
    lib.generate.argtypes=[u64,ptr,u64,ct.c_int,ct.c_int,ptr]
    lib.generate.restype=None
    lib.defect.argtypes=[ct.c_int,ct.c_int,ct.c_int,u64]
    lib.defect.restype=ct.c_int
    lib.evaluate.argtypes=[ptr,ct.c_int,ptr,ct.c_int,graph,ptr]
    lib.evaluate.restype=None
    return lib


def generate(editor,pool,seed,count,age):
    if len(pool)!=4 or not all(type(x)==int and 0<=x<2**64 for x in [editor,*pool]):
        raise ValueError('malformed program')
    out=np.empty(count,dtype=np.uint64)
    native().generate(editor,np.array(pool,dtype=np.uint64),seed,count,age,out)
    return out.tolist()


def evaluate(programs, rows, graphs=None):
    if not programs or any(type(p)!=int or p<0 or p>=2**64 for p in programs):
        raise ValueError('program size')
    if graphs is None:
        graphs=np.empty((0,32768),dtype=np.uint16)
    if graphs.ndim!=2 or graphs.shape[1]!=32768 or not rows:
        raise ValueError('oracle size')
    for k,r,s,seed,t in rows:
        if not (4<=t<=4096 and 0<=seed<2**64 and
                ((k in (4,5) and 0<=r<256 and 0<=s<256) or (k==0 and 0<=r<len(graphs)))):
            raise ValueError('unsafe task')
    out=np.empty((len(programs),len(rows),3),dtype=np.uint64)
    native().evaluate(np.asarray(programs,dtype=np.uint64),len(programs),
                      np.asarray(rows,dtype=np.uint64),len(rows),graphs,out)
    return out


@lru_cache(None)
def tasks():
    # Use only the statements of satisfiable equations from Study 4.
    known=[(f,r,s) for k,f,r,s in catalogue() if k==4]
    fs=sorted({L.lift(f,i,a,2) for f in {t[0] for t in known if L.full(t[0])}
               for i in range(4) for a in L.OPS})
    pairs={4:{(r,s) for f,r,s in known},5:{(r,s) for batch in scan(5,fs,L.RULES) for r,s in batch}}
    return {k:{a:sorted((r,s) for r,s in bank if REPS[r]==a)
               for a in sorted({REPS[r] for r,s in bank})} for k,bank in pairs.items()}


def partition(seed):
    xs=list(tasks()[4])
    Random(key(seed,'partition')).shuffle(xs)
    train,adapt,held=xs[:16],xs[16:24],xs[24:]
    held5=sorted(set(tasks()[5])-set(train)-set(adapt))
    return dict(train=train,adapt=adapt,held=held,held5=held5)


def episodes(width,families,draws,budget,seed):
    rng=Random(seed)
    return [(width,*rng.choice(tasks()[width][f]),rng.getrandbits(64),budget)
            for f in families for _ in range(draws)]


def graph_suite(seed,n,budget):
    # Vertex zero fixes the complement symmetry. An exhaustive oracle supplies
    # the exact deficit, never the optimum partition, to the private evaluator.
    rng=Random(seed)
    cuts=np.arange(32768,dtype=np.uint32)<<1
    graphs=[]
    costs=[]
    rows=[]
    for i in range(n):
        es={(rng.randrange(j),j) for j in range(1,16)}
        while len(es)<36:
            es.add(tuple(sorted(rng.sample(range(16),2))))
        edges=[(a,b,rng.randint(1,7)) for a,b in sorted(es)]
        value=np.zeros(len(cuts),dtype=np.uint32)
        for a,b,w in edges:
            value+=w*(((cuts>>a)^(cuts>>b))&1)
        costs.append(value.max()-value)
        graphs.append([edges,int(value.max())])
        rows.append((0,i,0,rng.getrandbits(64),budget))
    return rows, np.asarray(costs,dtype=np.uint16), graphs


def improve(pool,editor,rows,seed,count,age):
    proposals=generate(editor,pool,seed,count,age)
    programs=pool+proposals
    costs=evaluate(programs,rows)[:,:,0]
    scores=list(zip((costs!=0).sum(axis=1).tolist(),costs.sum(axis=1).tolist()))
    order=sorted(range(len(programs)),key=lambda j:scores[j])
    selected=list(dict.fromkeys(programs[j] for j in order))[:4]
    result=selected+[selected[0]]*(4-len(selected))
    return result,dict(editor=editor,age=age,programs=programs,scores=scores,
                       winner=order[0],pool=result,distinct=len(set(proposals)))


def fit(index,seed,config):
    k=key(seed,'fit',index)
    split=partition(k)
    pools={arm:[BASE]*4 for arm in ARMS}
    last=dict.fromkeys(ARMS,0)
    history={arm:[] for arm in ARMS}
    for g in range(config['generations']):
        rows=episodes(4,split['train'],config['repeats'],config['budget4'],key(k,'feedback',g))
        for arm,pool in pools.items():
            editor=dict(recursive=pool[0],frozen=BASE,local=LOCAL,random=RANDOM)[arm]
            new,log=improve(pool,editor,rows,key(k,'proposal',g),config['proposals'],last[arm])
            history[arm].append(log)
            last[arm]=0 if new[0]!=pool[0] else last[arm]+config['proposals']
            pools[arm]=new
    if history['recursive'][0]!=history['frozen'][0]:
        raise ValueError('unequal start')
    return dict(index=index,split=split,history=history)
