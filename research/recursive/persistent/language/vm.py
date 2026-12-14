"""A fixed-width execution frame. Source programs and the vocabulary have separate lengths."""
import ctypes as ct
from functools import lru_cache
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from ..library import require
from ...codes.truth import REPS, RULES, verify
from ...discovery.independent import draws, mix, loss
from .algebra import LIMIT

_TMP = None


@lru_cache(1)
def native():
    global _TMP
    _TMP = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    root = Path(_TMP.name)
    path = root/('lang.dll' if os.name == 'nt' else 'lang.so')
    flags = ['-std=c++17', '-O3', '-Wall', '-Wextra', '-shared',
             str(Path(__file__).with_suffix('.cpp')), '-o', str(path)]
    if os.name == 'nt':
        compiler = shutil.which('clang++') or r'C:\Program Files\LLVM\bin\clang++.exe'
        flags += ['-Wl,/EXPORT:run_programs']
    else:
        compiler = os.environ.get('CXX', 'g++')
        flags.append('-fPIC')
    subprocess.run([compiler, *flags], check=True, cwd=root)
    lib = ct.CDLL(str(path))
    ptr = ct.POINTER(ct.c_uint64)
    lib.run_programs.argtypes = [ct.c_char_p, ct.c_int, ptr, ct.c_int, ptr]
    lib.run_programs.restype = None
    return lib


def evaluate(programs, tasks):
    require(programs and tasks and all(1 <= len(p) <= LIMIT and all(
        type(x) is int and 0 <= x <= 255 for x in p) for p in programs), 'invalid program')
    require(all(all(type(x) is int for x in row) and r in RULES and s in RULES and
                REPS[r] != REPS[s] and 0 <= seed < 2**64 and 4 <= horizon <= 4096
                for row in tasks for r, s, seed, horizon in [row]), 'bad task')
    code = b''.join(bytes(p+[224]*(LIMIT-len(p))) for p in programs)
    rows = (ct.c_uint64*(4*len(tasks)))(*(x for row in tasks for x in row))
    output = (ct.c_uint64*(2*len(programs)*len(tasks)))()
    native().run_programs(code, len(programs), rows, len(tasks), output)
    results = []
    for j in range(len(programs)):
        hits, cost = [], 0
        for i, (r, s, _, _) in enumerate(tasks):
            k = 2*(j*len(tasks)+i)
            cost += output[k]
            if not output[k]:
                f = output[k+1] << 1
                verify(4, f, r, s)
                hits.append([i, f])
        results.append(dict(hits=hits, loss=cost))
    return results


def apply(code, pool, bits, age, step, horizon, rng):
    """Pure Python interpreter for selectors and independent solver replay."""
    coin, noise, source, mask = (next(rng) for _ in range(4))
    limit = (1 << bits)-1
    result = pool[0]
    for i, byte in enumerate(code):
        noise, source = mix(noise+i), mix(source+i)
        if i == 8:
            coin = mix(coin)
        toss = coin >> (8*(i % 8)) & 255
        if not (True, toss < 128, toss < 64, toss < 32, age >= 8, age < 4,
                2*step >= horizon, False)[byte//32]:
            continue
        value = (pool[0], pool[1+(source >> 32) % 3], pool[(source >> 32) % 4],
                 source & limit)[byte//8 % 4]
        low = (1 << (noise % bits))-1
        result = (result ^ (low+1), result ^ (noise & mask & mix(noise)), value,
                  value ^ ((result ^ value) & noise), result & value, result | value,
                  result ^ value, (result & low) | (value & ~low))[byte % 8] & limit
    return result


def scalar(code, task):
    r, s, seed, horizon = task
    tape = draws(seed)
    pool = {}

    def insert(v):
        pool[v] = loss(4, r, s, v)
        if len(pool) > 4:
            del pool[sorted(pool, key=pool.get)[-1]]

    for _ in range(4):
        insert(next(tape) & 32767)
    age = 0
    for t in range(horizon-4):
        ordered = sorted(pool, key=pool.get)
        best = pool[ordered[0]]
        insert(apply(code, ordered+[ordered[0]]*(4-len(ordered)), 15, age, t, horizon-4, tape))
        age = age+1 if min(pool.values()) >= best else 0
    winner = min(pool, key=pool.get)
    return pool[winner], winner << 1
