"""Independent groupings, natural-order scalar partials, work ledgers and trial replay."""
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
from time import perf_counter

import numpy as np

from ..codes.truth import REPS
from ..scaling.policy import digest, require
from .domain import HERE, OUT, SHAPES, assessment, development, leaves, read
from .evidence import Partial, unpack
from .policy import arms, BUDGET
from .proof import certify
from .run import evidence, validate, write

_TEMP = None


@lru_cache(None)
def reviewer():
    global _TEMP
    _TEMP = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    dest = Path(_TEMP.name) / ('review.dll' if os.name == 'nt' else 'review.so')
    compiler = (shutil.which('clang++') or r'C:\Program Files\LLVM\bin\clang++.exe'
                if os.name == 'nt' else os.environ.get('CXX', 'g++'))
    args = ['-std=c++17', '-O3', '-Wall', '-Wextra', '-shared']
    if os.name != 'nt':
        args.append('-fPIC')
    subprocess.run([compiler, *args, str(HERE/'review.cpp'), '-o', str(dest)],
                   check=True, cwd=_TEMP.name)
    fn = ct.CDLL(str(dest)).inspect
    fn.argtypes = [ct.c_int, ct.c_uint64]*3+[ct.c_int, ct.c_int, ct.POINTER(ct.c_char)]
    fn.restype = ct.c_int
    return fn


@lru_cache(None)
def positions(k):
    return np.arange(1 << k, dtype=np.int64)


@lru_cache(15000)
def bits(k, f):
    return np.asarray([(f >> i) & 1 for i in range(1 << k)], dtype=np.int64)


def half(first, second):
    p, a, r, middle = first
    q, b, other, t = second
    require(middle == other, 'alignment')
    k = p+q-1
    word = positions(k)
    index = sum(bits(p, a)[(word >> j) % (1 << p)] << j for j in range(q))
    table = bits(q, b)[index]
    words = positions(k+3)
    y = sum(table[(words >> j) % (1 << k)] << j for j in range(4))
    support = sum(1 << int(i) for i in np.flatnonzero(np.bincount(y)))
    triples = sum(1 << int(i) for i in np.flatnonzero(np.bincount(y >> 1)))
    return Partial(k, not np.array_equal(table[::2], table[1::2]),
                   not np.array_equal(*np.split(table, 2)), triples, support, REPS[r] != REPS[t])


def bill(program, source, laws, halves, k, outcome):
    # A scalar interpreter with short circuit evaluation, independent of the vector costs.
    paid = 0
    allocated = set()
    if program == 'strict':
        for v in halves:
            paid += 1
            if v.distinct:
                paid += 2 << v.width
                if v.low and v.high:
                    paid += 4 << v.width
                    if v.triples == 255:
                        break
        else:
            return paid, False
    else:
        for tag, test in program:
            j = int(tag == 'S')
            v = halves[j]
            if j not in allocated:
                paid += 1 << v.width
                allocated.add(j)
            if test == 'W':
                clauses = laws[('prefix', 'suffix')[j]][source]
                paid += (8 << v.width)+len(clauses)
                ok = all(v.words & m for m in clauses)
            elif test == 'E':
                paid += 1 << v.width
                ok = v.low and v.high
            else:
                require(test == 'T', 'unknown operation')
                paid += 4 << v.width
                ok = v.triples == 255
            if not ok:
                return paid, False
        if not allocated:
            paid += 1 << min(v.width for v in halves)
    paid += 2 << k
    if outcome != 1:
        paid += 4 << k
        if outcome == 0:
            paid += 4 << k
    return paid, True


def inspect(data, expected_paths, model, report, seed):
    require([tuple(p[:3]) for p in data['paths']] == expected_paths, 'proposal order')
    rows = leaves()
    halves = unpack(data)
    need = {pair for i, j, c in expected_paths for pair in ((i, j), (j, c))}
    require(len(halves) == len(data['partials']) and need == set(halves), 'partial inventory')
    for (i, j), v in halves.items():
        require(v == half(rows[i], rows[j]), 'partial signature')
    native = reviewer()
    buffers = {}
    totals = Counter()
    groups = defaultdict(list)
    methods = arms(model)
    ledger = {name: [] for name in methods}
    recoveries = Counter()
    examples = {}
    for index, (i, j, c, k, code, fingerprint) in enumerate(data['paths']):
        a, b, d = rows[i], rows[j], rows[c]
        r, t = a[2], d[3]
        require(REPS[r] != REPS[t] and k == a[0]+b[0]+d[0]-2, 'final statement')
        if k not in buffers:
            buffers[k] = ct.create_string_buffer(1 << k)
        out = buffers[k]
        answer = native(*a[:2], *b[:2], *d[:2], r, t, out)
        require(answer == code and answer >= 0 and sha256(out.raw).hexdigest() == fingerprint,
                'classification, identity or truth-table mismatch')
        totals['words'] += 4 << k
        totals[['valid', 'endpoint', 'triple'][code]] += 1
        groups[k, r, t].append(index)
        pair = (halves[i, j], halves[j, c])
        if code == 0:
            if not any(v.full for v in pair):
                label = '/'.join('+'.join(v.pending) for v in pair)
                recoveries[label] += 1
                examples.setdefault('strict', [i, j, c])
            for side, v in zip(('prefix', 'suffix'), pair):
                rules = model['laws'][side]
                require(not set(rules['atoms']).intersection(v.pending)
                        and all(v.words & m for m in rules['proven']), 'counterexample to theorem')
                for m in rules['empirical']:
                    if not v.words & m:
                        examples.setdefault(side, [i, j, c, m, v.words])
                        break
        if report:
            for name, (prog, source) in methods.items():
                ledger[name].append(bill(prog, source, model['laws'], pair, k, code))
    if report:
        rng = np.random.default_rng(int(digest([seed, k, 'orders'])[:16], 16))
        for name, records in ledger.items():
            actual = report['arms'][name]
            require(digest([[x for x, _ in records], [int(v) for _, v in records]]) ==
                    actual['digest'], 'cost or admission drift')
        solved = {name: [0]*report['runs'] for name in ledger}
        for (k, r, t), indices in groups.items():
            if not any(data['paths'][i][4] == 0 for i in indices):
                continue
            for z in range(report['runs']):
                order = rng.permutation(indices)
                for name, records in ledger.items():
                    left = BUDGET << k
                    for i in order:
                        work, passed = records[i]
                        left -= work
                        if left < 0:
                            break
                        if passed and data['paths'][i][4] == 0:
                            solved[name][z] += 1
                            break
        require(all(solved[n] == report['arms'][n]['solves'] for n in solved), 'budget drift')
    return dict(checked=len(expected_paths), partials=len(halves), counts=dict(totals),
                blocked=dict(recoveries), examples=examples)


def audit(out):
    design = validate(out)
    model = read(out/'fit.json')
    summary = read(out/'summary.json')
    ticket = read(out/'seed.json')
    require(model['design'] == design and ticket == summary['ticket'] and
            digest(model) == ticket['fit'] and certify(model['laws']) == model['proofs'] and
            digest(summary) == read(out/'timing.json')['summary'], 'seal')
    seed = ticket['seed']
    result = {}
    for key in ('development', *map(str, SHAPES)):
        data = evidence(out/(key+'.json.gz'))
        panel = summary['panels'].get(key)
        require(digest(data) == (panel['graph'] if panel else model['development']), 'evidence drift')
        paths = assessment(int(key), seed) if panel else development()
        result[key] = inspect(data, paths, model, panel, seed)
        print('Verified', key, result[key], flush=True)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, nargs='?', default=OUT)
    out = parser.parse_args().out
    start = perf_counter()
    result = audit(out)
    path = out/'audit.json'
    if path.exists():
        require(read(path) == result, 'audit mismatch')
    else:
        write(path, result)
    print('Seconds', perf_counter()-start)
