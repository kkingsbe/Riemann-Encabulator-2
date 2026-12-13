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
from ..scaling.policy import EXPERT

HERE = Path(__file__).resolve().parent
_TEMP = None
EARLY_PILOT = False


@lru_cache(None)
def library():
    global _TEMP
    _TEMP = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    path = Path(_TEMP.name) / ('study.dll' if os.name == 'nt' else 'study.so')
    cmd = ['-std=c++17', '-Wall', '-Wextra', '-O3', '-shared', str(HERE/'assisted.cpp'), '-o', str(path)]
    if os.name == 'nt':
        compiler = shutil.which('clang++') or r'C:\Program Files\LLVM\bin\clang++.exe'
        cmd += ['-Wl,/EXPORT:evaluate,/EXPORT:evaluate6,/EXPORT:assisted,/EXPORT:scan']
    else:
        compiler = os.environ.get('CXX', 'g++')
        cmd.append('-fPIC')
    subprocess.run([compiler, *cmd], check=True, cwd=_TEMP.name)
    lib = ct.CDLL(str(path))
    u64 = np.ctypeslib.ndpointer(dtype=np.uint64, flags='C_CONTIGUOUS')
    u16 = np.ctypeslib.ndpointer(dtype=np.uint16, flags='C_CONTIGUOUS')
    lib.evaluate.argtypes = [u64, ct.c_int, u64, ct.c_int, u16, u64]
    lib.evaluate6.argtypes = [u64, ct.c_int, u64, ct.c_int, u64]
    lib.assisted.argtypes = [ct.c_uint64, u64, ct.c_int, u64, ct.c_int, u64, ct.c_uint]
    lib.scan.argtypes = [ct.c_int]*3 + [ct.c_char_p]*5 + [ct.POINTER(ct.c_int16)]
    lib.evaluate.restype = lib.evaluate6.restype = lib.scan.restype = None
    lib.assisted.restype = None
    return lib



def solve(rows, prefixes=()):
    """Return unassisted solver followed by one solver per 25-table prefix."""
    if not rows or any(len(row) != 5 or any(type(x) != int for x in row)
                       or row[0] not in (5, 6) or row[0] != rows[0][0]
                       or row[1] not in truth.RULES or row[2] not in truth.RULES
                       or not 0 <= row[3] < 2**64 or row[4] != {5: 256, 6: 512}[row[0]]
                       for row in rows):
        raise ValueError('invalid tasks')
    if any(len(p) != 25 or any(type(x) != int or not 0 <= x < 2**63 for x in p)
           for p in prefixes):
        raise ValueError('bad prefix')
    out = np.empty((1+len(prefixes), len(rows), 3), dtype=np.uint64)
    tasks = np.asarray(rows, dtype=np.uint64)
    if rows[0][0] == 5:
        if prefixes:
            raise ValueError('expert only at five bits')
        library().evaluate(np.array([EXPERT], dtype=np.uint64), 1, tasks, len(rows),
                           np.empty(0, dtype=np.uint16), out)
    else:
        library().assisted(EXPERT, np.asarray(prefixes, dtype=np.uint64), len(out),
                           tasks, len(rows), out, 4 if EARLY_PILOT else 487)
    return out


@lru_cache(40000)
def bits(k, f):
    return truth.table(k, f)


def scan(k, fs, rules):
    if (k not in (4, 5) or not fs or not all(truth.valid(k, f) for f in fs)
            or not rules or any(type(r) != int or r not in truth.RULES for r in rules)):
        raise ValueError('invalid scan')
    out = np.empty((len(fs), len(rules)), dtype=np.int16)
    tables = b''.join(bits(k, f) for f in fs)
    library().scan(k, len(fs), len(rules), bytes(rules), truth.updates(k),
                   truth.REPS, truth.SKIP, tables, out.ctypes.data_as(ct.POINTER(ct.c_int16)))
    laws = {}
    for i, j in zip(*np.where(out >= 0)):
        f, r, s = fs[i], rules[j], int(out[i, j])
        truth.verify(k, f, r, s)
        laws.setdefault(f, []).append([r, s])
    return laws
