"""One isolated native evaluator per method, with cold tables and cumulative counters."""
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
ARMS = ('learned', 'blocked', 'direct', 'hand', 'compact', 'full', 'minimal', 'bound')
# Opcodes 8 and 9 are right and left endpoint tests. 10 tests all triples.
def endpoints(mask):
    return [8*1024+mask, 9*1024+mask]


def sliding(mask):
    return 10*1024+mask


def catalogue():
    # All 32 tests, stronger masks first, stop on the first proof of failure.
    return [op for mask in range(31, 0, -2) for op in (*endpoints(mask), sliding(mask))]


BASE = dict(blocked=[], direct=[], hand=[sliding(15)],
            compact=endpoints(15)+[sliding(31)], full=catalogue(), minimal=endpoints(31)+endpoints(15)+[sliding(31)], bound=[])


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
    subprocess.run([compiler, *args, str(HERE/'engine.cpp'), '-o', str(file)],
                   check=True, cwd=_TEMP.name)
    lib = ct.CDLL(str(file))
    u64 = np.ctypeslib.ndpointer(dtype=np.uint64, flags='C_CONTIGUOUS')
    i32 = np.ctypeslib.ndpointer(dtype=np.int32, flags='C_CONTIGUOUS')
    lib.fit.argtypes = [u64, ct.c_int, u64, ct.c_int, u64]
    lib.fit.restype = None
    lib.evaluate.argtypes = [u64, i32, ct.c_int, i32, ct.c_int, ct.c_int, i32, u64]
    lib.evaluate.restype = None
    return lib


def array(rows):
    require(rows and all(4 <= p <= 6 and 4 <= q <= 6 and 0 < f < 1 << (1 << p)
                         and 0 < g < 1 << (1 << q) and not (f | g) & 1 and
                         0 <= r < 256 and 0 <= t < 256 for p, f, q, g, r, t in rows), 'rows')
    return np.array(rows, dtype=np.uint64)


def fit(training, tuning):
    out = np.zeros(24, dtype=np.uint64)
    library().fit(array(training), len(training), array(tuning), len(tuning), out)
    work, n, *rest = out.tolist()
    codes = rest[:n]
    records = out[10:10+int(out[9])*3].reshape(-1, 3).tolist()
    # Intervention arms build either an enabled program or the empty one.
    length, _ = min(([k, w] for k, w, _ in records if k or not n), key=lambda a: (a[1], a[0]))
    stats = dict(derive=work, proposed=codes, tuning=[[k, w] for k, w, _ in records],
                 selected=codes[:length], learned=work+sum(w for k, w, _ in records if k or not n),
                 blocked=work+records[0][1])
    times = dict(learned=int(out[8])+sum(t for k, _, t in records if k or not n),
                 blocked=int(out[8])+records[0][2])
    return stats, times


def execute(rows, offsets, arm, program):
    codes = program if arm == 'learned' else BASE[arm]
    require(all(0 < c < 11*1024 and c & 255 and c & 512 == 0 for c in codes), 'instruction')
    require(len(rows) == offsets[-1] and offsets[0] == 0 and
            all(a < b for a, b in zip(offsets, offsets[1:])), 'bad block')
    n = len(offsets)-1
    stats = np.zeros((n, 6), dtype=np.uint64)
    log = np.full(len(rows), -1024, dtype=np.int32)
    library().evaluate(rows, np.asarray(offsets, dtype=np.int32), n, np.asarray(codes, dtype=np.int32),
                       len(codes), int(arm == 'bound'), log, stats)
    require(stats[-1, 0] > 0 and not np.any(log == -2048), 'failed identity')
    return log.tolist(), stats[:, [0, 1, 2, 3, 5]].tolist(), stats[:, 4].tolist()
