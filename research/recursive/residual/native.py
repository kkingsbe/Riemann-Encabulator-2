"""Checked C++ bindings. The training clock is never included in the frozen model."""
import ctypes as ct
from functools import lru_cache
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from ..scaling.policy import require
from ..economy.native import array

HERE = Path(__file__).resolve().parent
_TEMP = None

ARMS = ('learned', 'removed', 'unguarded', 'compact', 'bounded', 'complete', 'wide')
TRAINED = ARMS[:3]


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
    subprocess.run([compiler, *args, str(HERE/'paths.cpp'), '-o', str(file)],
                   check=True, cwd=_TEMP.name)
    lib = ct.CDLL(str(file))
    u64 = np.ctypeslib.ndpointer(dtype=np.uint64, flags='C_CONTIGUOUS')
    i32 = np.ctypeslib.ndpointer(dtype=np.int32, flags='C_CONTIGUOUS')
    lib.develop.argtypes = [u64, ct.c_int, i32, ct.c_int, u64, u64]
    lib.develop.restype = None
    lib.apply_paths.argtypes = [u64, i32, ct.c_int, ct.c_int, u64, i32, u64]
    lib.apply_paths.restype = None
    return lib


def fit(training, labels=None):
    require(all(p+q==11 for p,_,q,*_ in training), 'development width')
    model = np.zeros(19, dtype=np.uint64)
    logs = np.zeros((len(training),42),dtype=np.uint64)
    require(labels is None or len(labels)==len(training), 'label length')
    prior = np.asarray(labels if labels is not None else [0],dtype=np.int32)
    require(prior.ndim==1 and prior.min()>=-1023, 'loss codes')
    library().develop(array(training), len(training), prior, int(labels is not None), model, logs)
    require(not model[18] and model[14] >= model[0] > 0, 'development mismatch')
    used = np.flatnonzero(logs.any(axis=1))
    return dict(model=model[:15].tolist(), indices=used.tolist(),
                evidence=logs[used].tolist()), int(model[15])


def execute(rows, offsets, arm, model):
    require(len(model)==15 and 0<=model[1]<=4 and
            all(0<=model[2+3*i]<4 and 1<=model[3+3*i]<=256 for i in range(model[1])), 'bad policy')
    require(rows.ndim == 2 and rows.shape[1]==6 and offsets[0]==0 and len(rows)==offsets[-1]
            and len(rows) and np.all(np.diff(offsets)>0), 'bad lists')
    require(np.all((rows[:,0]>=5) & (rows[:,0]<=6) & (rows[:,2]>=5) & (rows[:,2]<=6)),
            'unsupported widths')
    n = len(offsets)-1
    stamps = np.zeros((n,6), dtype=np.uint64)
    log = np.full(len(rows),-2,dtype=np.int32)
    library().apply_paths(rows, offsets, n, ARMS.index(arm), np.asarray(model,dtype=np.uint64),
                          log, stamps)
    require(stamps[-1,0] > 0 and not np.any(log == -1), 'identity failure')
    return log, stamps
