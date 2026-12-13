"""Checked bindings for the historical solver, wider solver and catalogue scan."""
import ctypes as ct
from functools import lru_cache
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np

from ..codes import truth

HERE = Path(__file__).resolve().parent
_TEMP = None


@lru_cache(None)
def library():
    global _TEMP
    _TEMP = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    path = Path(_TEMP.name) / ('study.dll' if os.name == 'nt' else 'study.so')
    cmd = ['-std=c++17', '-Wall', '-Wextra', '-O3', '-shared', str(HERE/'wide.cpp'), '-o', str(path)]
    if os.name == 'nt':
        compiler = shutil.which('clang++') or r'C:\Program Files\LLVM\bin\clang++.exe'
        cmd += ['-Wl,/EXPORT:evaluate,/EXPORT:evaluate6,/EXPORT:loss6,/EXPORT:scan']
    else:
        compiler = os.environ.get('CXX', 'g++')
        cmd.append('-fPIC')
    subprocess.run([compiler, *cmd], check=True, cwd=_TEMP.name)
    lib = ct.CDLL(str(path))
    u64 = np.ctypeslib.ndpointer(dtype=np.uint64, flags='C_CONTIGUOUS')
    u16 = np.ctypeslib.ndpointer(dtype=np.uint16, flags='C_CONTIGUOUS')
    lib.evaluate.argtypes = [u64, ct.c_int, u64, ct.c_int, u16, u64]
    lib.evaluate6.argtypes = [u64, ct.c_int, u64, ct.c_int, u64]
    lib.loss6.argtypes = [ct.c_uint, ct.c_uint, ct.c_uint64]
    lib.scan.argtypes = [ct.c_int]*3 + [ct.c_char_p]*5 + [ct.POINTER(ct.c_int16)]
    lib.evaluate.restype = lib.evaluate6.restype = lib.scan.restype = None
    lib.loss6.restype = ct.c_int
    return lib


def evaluate(programs, rows, oracle=None):
    if not programs or any(type(p) != int or not 0 <= p < 2**64 for p in programs):
        raise ValueError('invalid program')
    if oracle is None:
        oracle = np.empty((0, 32768), dtype=np.uint16)
    if not rows or oracle.ndim != 2 or oracle.shape[1] != 32768:
        raise ValueError('empty block or invalid oracle')
    width = rows[0][0]
    for k, r, s, seed, n in rows:
        if (not all(type(v) == int for v in (k, r, s, seed, n)) or k != width
                or not (0 <= seed < 2**64 and 4 <= n <= 4096)
                or not ((k in (4, 5, 6) and 0 <= r < 256 and 0 <= s < 256)
                        or (k == s == 0 and 0 <= r < len(oracle)))):
            raise ValueError('invalid task or mixed widths')
    out = np.empty((len(programs), len(rows), 3), dtype=np.uint64)
    args = np.asarray(programs, dtype=np.uint64), len(programs), np.asarray(rows, dtype=np.uint64), len(rows)
    if width == 6:
        library().evaluate6(*args, out)
    else:
        library().evaluate(*args, oracle, out)
    return out


def scan(k, fs):
    if not fs or not all(truth.valid(k, f) for f in fs):
        raise ValueError('invalid encoding')
    rules = truth.RULES
    out = np.empty((len(fs), len(rules)), dtype=np.int16)
    tables = b''.join(truth.table(k, f) for f in fs)
    library().scan(k, len(fs), len(rules), bytes(rules), truth.updates(k),
                   truth.REPS, truth.SKIP, tables, out.ctypes.data_as(ct.POINTER(ct.c_int16)))
    return [(fs[i], rules[j], int(out[i, j])) for i, j in zip(*np.where(out >= 0))]
