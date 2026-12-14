"""The native benchmark uses a pinned, fixed-width projection of the proof graph."""
from hashlib import sha256
import sys
from time import perf_counter_ns
import ctypes as ct
from functools import lru_cache
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from ..codes.truth import RULES, REPS
from ..economy.native import array
from ..scaling.policy import require

HERE = Path(__file__).resolve().parent
_TEMP = None

ARMS = ('direct','memo','fresh','reuse','combined','removed')
PROOF = ARMS[2:]
ORBIT = np.array([REPS[i] if i in RULES else 255 for i in range(256)],dtype=np.uint8)
FIELDS = ('work','built','admitted','uses','proof','full','inherited','cache_hits','entries','ns')


@lru_cache(None)
def library():
    global _TEMP
    _TEMP = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    file = Path(_TEMP.name)/('cost.dll' if os.name == 'nt' else 'cost.so')
    compiler = (shutil.which('clang++') or r'C:\Program Files\LLVM\bin\clang++.exe'
                if os.name == 'nt' else os.environ.get('CXX', 'g++'))
    args = ['-std=c++17', '-O3', '-Wall', '-Wextra', '-shared']
    if os.name != 'nt':
        args.append('-fPIC')
    subprocess.run([compiler, *args, str(HERE/'verify.cpp'), '-o', str(file)],
                   check=True, cwd=_TEMP.name)
    lib = ct.CDLL(str(file))
    u64 = np.ctypeslib.ndpointer(dtype=np.uint64, flags='C_CONTIGUOUS')
    i32 = np.ctypeslib.ndpointer(dtype=np.int32, flags='C_CONTIGUOUS')
    u8 = np.ctypeslib.ndpointer(dtype=np.uint8, flags='C_CONTIGUOUS')
    lib.trial.argtypes = [u64,i32,i32,ct.c_int,ct.c_int,u64,ct.c_int,u8,i32,u64]
    lib.trial.restype = ct.c_int
    return lib


def prepare(tasks,laws):
    rows,indices,offsets = [],[],[0]
    for (r,t),zs in tasks:
        require(r in RULES and t in RULES and REPS[r]!=REPS[t] and zs, 'bad statement')
        for i,j in zs:
            require(0<=i<len(laws) and 0<=j<len(laws),'bad recipe index')
            (p,f,x,y),(q,g,u,v) = laws[i],laws[j]
            require(r==x and y==u and t==v and p in (5,6) and q in (5,6),'bad recipe')
            rows.append((p,f,q,g,r,t))
            indices.append((i,j))
        offsets.append(len(rows))
    return array(rows),np.asarray(indices,dtype=np.int32),np.asarray(offsets,dtype=np.int32)


def execute(batch,arm,bank):
    rows,ids,offsets = batch
    n = len(offsets)-1
    require(sys.byteorder=='little' and n>0 and offsets.ndim==1 and offsets[0]==0
            and offsets[-1]==len(rows) and np.all(np.diff(offsets)>0)
            and rows.shape==(len(rows),6) and ids.shape==(len(rows),2)
            and np.all((rows[:,[0,2]]>=5) & (rows[:,[0,2]]<=6))
            and np.all(rows[:,4:]<256) and np.all(ids>=0), 'invalid input')
    stats = np.zeros((n,10),dtype=np.uint64)
    log = np.full(len(rows),-2,dtype=np.int32)
    load_ns = load_work = 0
    table = np.empty(0,dtype=np.uint64)
    if arm in PROOF:
        path, seal = bank
        start = perf_counter_ns()
        raw = path.read_bytes()
        require(len(raw)%32==0 and sha256(raw).hexdigest()==seal,'bad projection')
        table = np.frombuffer(raw,dtype='<u8')
        load_work = 2*len(table)
        load_ns = perf_counter_ns()-start
    status = library().trial(rows,ids,offsets,n,ARMS.index(arm),table,len(table)//4,ORBIT,log,stats)
    require(status==0,'invalid premise or identity')
    require(stats[-1,0]>0 and not np.any(log==-1), 'incomplete')
    stats[:,0] += load_work
    stats[:,9] += load_ns
    return log,stats,load_work,load_ns
