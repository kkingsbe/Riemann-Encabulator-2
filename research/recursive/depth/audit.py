"""Recompute accepted truth tables by enumeration and certify every rejection."""
import argparse
from collections import Counter, defaultdict
import ctypes as ct
from functools import lru_cache
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np

from ..codes.truth import REPS
from ..scaling.policy import digest, require
from .run import OUT, HERE, archive, catalogue, read, write

_TEMP = None


@lru_cache(None)
def native():
    global _TEMP
    _TEMP = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    file = Path(_TEMP.name) / ('check.dll' if os.name == 'nt' else 'check.so')
    compiler = (shutil.which('clang++') or r'C:\Program Files\LLVM\bin\clang++.exe'
                if os.name == 'nt' else os.environ.get('CXX', 'g++'))
    args = ['-std=c++17', '-O3', '-Wall', '-Wextra', '-shared']
    if os.name != 'nt':
        args.append('-fPIC')
    subprocess.run([compiler, *args, str(HERE/'enumerate.cpp'), '-o', str(file)],
                   check=True, cwd=_TEMP.name)
    fn = ct.CDLL(str(file)).enumerate_join
    fn.argtypes = [ct.c_int, ct.c_char_p, ct.c_int, ct.c_char_p, ct.c_int, ct.c_int,
                   ct.POINTER(ct.c_char)]
    fn.restype = ct.c_int
    return fn


def leaf(k, f):
    return bytes((f >> int(format(i, '0%db' % k)[::-1], 2)) & 1 for i in range(1 << k))


def fingerprint(i, raw):
    if len(raw) <= 1024:
        return small(i, raw)
    return split(i, raw)


@lru_cache(30000)
def small(i, raw):
    return split(i, raw)


def split(i, raw):
    # Split a truth table into its two cofactors. No symbolic operation is used.
    if len(raw) == 1:
        return sha256(raw).digest()
    mid = len(raw) // 2
    a, b = raw[:mid], raw[mid:]
    if a == b:
        return fingerprint(i+1, a)
    return sha256(b'N' + bytes([i]) + fingerprint(i+1, a) + fingerprint(i+1, b)).digest()


def statement(k, r, t, raw):
    require(len(raw) == 1 << k, 'input width')
    return [k, r, t, fingerprint(0, raw).hex()]


def all_pairs(maps, lo, hi):
    by_source = defaultdict(list)
    for j in range(hi):
        by_source[maps[j][1]].append(j)
    return {(i, j) for i in range(hi) for j in by_source[maps[i][2]]
            if max(i, j) >= lo and REPS[maps[i][1]] != REPS[maps[j][2]]}


def audit(out):
    data = archive(out)
    fn = native()
    maps, waves = data['maps'], data['waves']
    rows = catalogue()
    inputs = {i: leaf(k, f) for i, (k, f, _, _) in enumerate(rows)}
    packed = {}
    for i, (k, _, r, t) in enumerate(rows):
        require(statement(k, r, t, inputs[i]) == maps[i], 'leaf')
    uses = Counter(x for log in waves for a, b, *_ in log for x in (a, b))
    seen = {tuple(m) for m in maps[:len(rows)]}
    counts = Counter()
    lo, hi = 0, len(rows)
    reports = []
    buffers = {}
    for wave, log in enumerate(waves, 1):
        pool = all_pairs(maps, lo, hi)
        end = hi
        for a, b, outcome, dest, _ in log:
            require((a, b) in pool, 'wrong generation or duplicate trial')
            pool.remove((a, b))
            p, r, s, _ = maps[a]
            q, u, t, _ = maps[b]
            k = p+q-1
            require(k <= 22 and s == u, 'enumerator limit or middle rule')
            if k not in buffers:
                buffers[k] = ct.create_string_buffer(1 << k)
            buf = buffers[k]
            for i in (a, b):
                if i not in inputs:
                    inputs[i] = np.unpackbits(packed.pop(i)).tobytes()
            status = fn(p, inputs[a], q, inputs[b], r, t, buf)
            require(status in (0, 1, 2), 'update or normalization failure')
            for i in (a, b):
                uses[i] -= 1
                if uses[i] == 0:
                    del inputs[i]
            counts['join_words'] += 1 << k
            if status != 1:
                counts['update_words'] += 4 << k
            if status:
                require(dest == -1 and outcome == ('endpoint' if status == 1 else 'triple'),
                        'false rejection')
            else:
                raw = buf.raw
                claim = statement(k, r, t, raw)
                new = tuple(claim) not in seen
                require(0 <= dest < len(maps) and maps[dest] == claim, 'binding')
                require(outcome == ('new' if new else 'duplicate'), 'novelty')
                if new:
                    require(dest == end, 'ordering')
                    end += 1
                    seen.add(tuple(claim))
                    if uses[dest]:
                        if k >= 13:
                            packed[dest] = np.packbits(np.frombuffer(raw, dtype=np.uint8))
                        else:
                            inputs[dest] = raw
            counts[outcome] += 1
        require(not pool or (wave == len(waves) and data['stop'] != 'closed'), 'missed proposal')
        reports.append(dict(g=wave, checked=len(log), remaining=len(pool), maps=end))
        print('Audited', reports[-1], flush=True)
        lo, hi = hi, end
    require(hi == len(maps) and not any(uses.values()), 'coverage')
    return dict(graph=digest(data), counts=dict(counts), waves=reports)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, nargs='?', default=OUT)
    path = parser.parse_args().out
    report = audit(path)
    file = path/'audit.json'
    if file.exists():
        require(read(file) == report, 'audit drift')
    else:
        write(file, report)
    print(report['counts'])
