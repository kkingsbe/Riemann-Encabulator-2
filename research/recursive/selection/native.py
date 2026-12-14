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

HERE = Path(__file__).resolve().parent
_TEMP = None
from ..economy.native import array

ARMS = ('learned', 'blocked', 'direct', 'order', 'hand', 'compact', 'size',
        'group_hand', 'group_compact')
ACTIONS = ('direct', 'hand', 'compact', 'ends', 'windows', 'both')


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
    subprocess.run([compiler, *args, str(HERE/'chooser.cpp'), '-o', str(file)],
                   check=True, cwd=_TEMP.name)
    lib = ct.CDLL(str(file))
    u64 = np.ctypeslib.ndpointer(dtype=np.uint64, flags='C_CONTIGUOUS')
    i32 = np.ctypeslib.ndpointer(dtype=np.int32, flags='C_CONTIGUOUS')
    lib.calibrate.argtypes = [u64, ct.c_int, u64, ct.c_int, u64]
    lib.calibrate.restype = None
    lib.search_groups.argtypes = [u64, i32, ct.c_int, ct.c_int, u64, i32, u64]
    lib.search_groups.restype = None
    return lib


def fit(training, tuning):
    require(all(z[0]+z[2] == 9 for z in training+tuning), 'development width')
    out = np.zeros(37, dtype=np.uint64)
    library().calibrate(array(training), len(training), array(tuning), len(tuning), out)
    require(not out[35] and out[34] >= out[0] > 0, 'invalid calibration')
    return out[:35].tolist(), int(out[36])


def execute(rows, offsets, arm, model):
    require(len(model) == 35 and all(0 <= x < 256 for x in model[8:10]), 'bad model')
    require(rows.ndim == 2 and rows.shape[1] == 6 and len(rows) == offsets[-1] and offsets[0] == 0
            and len(rows) and all(0 < b-a <= 16 for a, b in zip(offsets, offsets[1:])), 'bad block')
    k = int(rows[0, 0]+rows[0, 2])-1
    require(k in (8, 10) and np.all((rows[:, 0]+rows[:, 2] == k+1)
            & (rows[:, 0] >= 4) & (rows[:, 0] <= 6)
            & (rows[:, 2] >= 4) & (rows[:, 2] <= 6)), 'bad width')
    n = len(offsets)-1
    stats = np.zeros((n, 7), dtype=np.uint64)
    log = np.zeros(len(rows), dtype=np.int32)
    library().search_groups(rows, np.array(offsets, dtype=np.int32), n, ARMS.index(arm),
                            np.array(model, dtype=np.uint64), log, stats)
    require(stats[-1, 0] > 0 and not np.any(log < 0), 'failed identity')
    visits = [log[a:b][log[a:b] > 0].tolist() for a, b in zip(offsets, offsets[1:])]
    return [visits, stats[:, 0].tolist(), stats[n//2-1, 1:6].tolist(),
            stats[-1, 1:6].tolist()], stats[:, 6].tolist()
