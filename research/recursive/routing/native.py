"""Score all tool proposals and preserve the original 512-attempt expert."""
import ctypes as ct
from functools import lru_cache
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np

from ..codes.truth import RULES, verify
from .catalogue import HERE, apply
from ..scaling.policy import EXPERT

_TEMP = None


@lru_cache(None)
def library():
    global _TEMP
    _TEMP = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    path = Path(_TEMP.name) / ('study.dll' if os.name == 'nt' else 'study.so')
    cmd = ['-std=c++17', '-Wall', '-Wextra', '-O3', '-shared', str(HERE/'seven.cpp'), '-o', str(path)]
    if os.name == 'nt':
        compiler = shutil.which('clang++') or r'C:\Program Files\LLVM\bin\clang++.exe'
        cmd += ['-Wl,/EXPORT:evaluate6,/EXPORT:defects,/EXPORT:expert7']
    else:
        compiler = os.environ.get('CXX', 'g++')
        cmd.append('-fPIC')
    subprocess.run([compiler, *cmd], check=True, cwd=_TEMP.name)
    lib = ct.CDLL(str(path))
    u64 = np.ctypeslib.ndpointer(dtype=np.uint64, flags='C_CONTIGUOUS')
    i32 = np.ctypeslib.ndpointer(dtype=np.int32, flags='C_CONTIGUOUS')
    lib.evaluate6.argtypes = [u64, ct.c_int, u64, ct.c_int, u64]
    lib.expert7.argtypes = [u64, ct.c_int, u64]
    lib.defects.argtypes = [ct.c_int]*3+[u64, ct.c_int, i32]
    lib.evaluate6.restype = lib.expert7.restype = lib.defects.restype = None
    return lib


def expert(k, tasks):
    if k not in (6, 7) or not tasks or any(
            type(r) != int or type(s) != int or r not in RULES or s not in RULES
            or type(seed) != int or not 0 <= seed < 2**64 for r, s, seed in tasks):
        raise ValueError('invalid tasks')
    rows = np.array([(k, r, s, seed, 512) for r, s, seed in tasks], dtype=np.uint64)
    out = np.empty((len(rows), k-3), dtype=np.uint64)
    if k == 6:
        library().evaluate6(np.array([EXPERT], dtype=np.uint64), 1, rows, len(rows), out)
        return [[loss, v*2, first] for loss, v, first in out.tolist()]
    library().expert7(rows, len(rows), out)
    return [[loss, (lo+(hi << 64))*2, first] for loss, lo, hi, first in out.tolist()]


def losses(k, r, s, fs):
    if (k not in (6, 7) or r not in RULES or s not in RULES or not fs or
            any(type(f) != int or f < 0 or f & 1 or f.bit_length() > 2**k for f in fs)):
        raise ValueError('invalid coordinate or statement')
    pairs = np.array([(f % 2**64, f >> 64) for f in fs], dtype=np.uint64)
    out = np.empty(len(fs), dtype=np.int32)
    library().defects(k, r, s, pairs, len(fs), out)
    return out.tolist()


@lru_cache(40000)
def trial(k, r, s, plan):
    """The full tail is charged, including repeats. Report the first proof."""
    if len(plan) != 25:
        raise ValueError('tail budget')
    fs = [apply(k, r, s, recipe) for recipe in plan]
    costs = losses(k, r, s, fs)
    for f, cost in zip(fs, costs):
        if not cost:
            verify(k, f, r, s)
    if 0 in costs:
        j = costs.index(0)
        return (488+j, fs[j], 0)
    return (0, 0, min(costs))
