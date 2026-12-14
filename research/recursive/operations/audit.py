"""Recompute local identities, unbalanced outputs, costs and all paired decisions."""
import argparse
from collections import Counter, defaultdict
import ctypes as ct
from functools import lru_cache
from hashlib import sha256
import os
from pathlib import Path
from random import Random
import shutil
import subprocess
import tempfile

from ..conjectures.domain import DEV, REPS, leaves, read, validate_leaves
from ..conjectures.run import evidence, record
from ..scaling.policy import digest, require
from .domain import PANELS, rules, sample
from .reach import HERE, OUT, history
from .run import deploy, validate


@lru_cache(None)
def reviewer():
    temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    target = Path(temp.name)/('review.dll' if os.name == 'nt' else 'review.so')
    cc = (shutil.which('clang++') or r'C:\Program Files\LLVM\bin\clang++.exe'
          if os.name == 'nt' else os.environ.get('CXX', 'g++'))
    subprocess.run([cc, '-std=c++17', '-O3', '-Wall', '-Wextra', '-shared',
                    *([] if os.name == 'nt' else ['-fPIC']), str(HERE/'review.cpp'),
                    '-o', str(target)], check=True, cwd=temp.name)
    fn = ct.CDLL(str(target)).check
    fn.argtypes = [ct.POINTER(ct.c_int), ct.POINTER(ct.c_uint64), ct.c_int, ct.c_int,
                   ct.POINTER(ct.c_int), ct.POINTER(ct.c_char)]
    fn.restype = ct.c_int
    fn.tempdir = temp
    return fn


@lru_cache(None)
def buffer(k):
    return ct.create_string_buffer(1 << k)


def inspect(path):
    r, *_, t = rules(path)
    widths, codes, _, _ = zip(*(leaves()[i] for i in path))
    k = sum(widths)-3
    require(all(4 <= p <= 6 for p in widths), 'leaf shape')
    facts = (ct.c_int*20)()
    raw = buffer(k)
    code = reviewer()((ct.c_int*4)(*widths), (ct.c_uint64*4)(*codes), r, t, facts, raw)
    require(code in (0, 1, 2), 'normalization or update')
    flags = {s: [n, bool(e), bool(c), w] for s, (n, e, c, w) in zip(
        ('AB', 'BC', 'CD', 'ABC', 'BCD'), zip(*[iter(facts)]*4))}
    return [list(path), code, sha256(raw.raw).hexdigest() if code == 0 else None, flags]


def bill(row, program):
    path, code, h, flags = row
    built = set()
    work = 0
    for token in program['order']:
        s, c = token[:-1], token[-1]
        n, ends, coverage, words = flags[s]
        built.add(s)
        if s == 'ABC':
            built.add('AB')
        if s == 'BCD':
            built.add('CD')
        masks = program['masks'].get(token, [])
        work += n*dict(E=1, T=4, W=8)[c]+len(masks)
        if not dict(E=ends, T=coverage, W=all(words & x for x in masks))[c]:
            return [token, work+sum(flags[x][0] for x in built), None]
    k = sum(leaves()[i][0] for i in path)-3
    work += (2 if code == 1 else 10) << k
    return [code, work+sum(flags[x][0] for x in built | {'AB', 'CD'}), h]


def audit(out):
    lock = validate(out)
    summary, obj = read(out/'summary.json'), read(out/'fit.json')
    draw = read(out/'seed.json')
    require(obj['lock'] == lock and draw == summary['draw'] and digest(obj) == draw['fit'], 'seal')
    data = evidence(out/'development.json.gz')
    require(digest(data) == obj['development'], 'development evidence')
    train = sample('development', 'study-8h-c')
    require([r[0] for r in data['rows']] == list(map(list, train)), 'training sample')
    validate_leaves(range(len(leaves())))
    training_cost = 0
    costs = Counter()
    for i, path in enumerate(train):
        row = inspect(path)
        require(row == data['rows'][i], 'development fact')
        training_cost += sum(14*v[0] for v in row[-1].values())+((2 if row[1] == 1 else 10) << 13)
        for arm in ('compiled', 'empirical'):
            costs[arm] += bill(row, obj[arm]['plan'])[1]
    require(training_cost == data['work'], 'common charge')
    for arm, value in costs.items():
        require(obj[arm]['work'] == value and obj[arm]['development_cost'] ==
                training_cost+sum(obj[arm]['scoring'].values()), 'development bill')
    print('Training audited', len(train), flush=True)
    names = summary['arms']
    traces = {arm: evidence(out/(arm+'.json.gz')) for arm in names}
    for arm, entry in traces.items():
        require((entry['method'], entry['plan']) == deploy(arm, obj), 'loaded plan')
    base, prior = history()
    result = {}
    sources = {REPS[rules(path)[0]] for path in train}
    for name, panel in summary['panels'].items():
        paths = evidence(out/(name+'.json.gz'))
        require(digest(paths) == panel['proposals'] and paths == list(map(list, sample(
                name, draw['seed']))) and len(paths) == panel['paths'], 'proposals')
        groups = defaultdict(list)
        counts, accepted = Counter(), set()
        for i, path in enumerate(paths):
            r, *_, t = rules(path)
            require(REPS[r] not in sources and tuple(leaves()[j][0] for j in path)
                    == PANELS[name][0], 'held-out shape')
            if name.startswith('transfer'):
                require(REPS[r] not in DEV | {36}, 'pilot leak')
            row = inspect(path)
            counts[str(row[1])] += 1
            if row[1] == 0:
                accepted.add((REPS[r], REPS[t]))
            groups[r, t].append(i)
            for arm in names:
                trace = traces[arm]['trace'][name]
                require(bill(row, traces[arm]['plan']) == trace[i], 'decision or charge')
                require(arm == 'empirical' or trace[i][2] == row[2], 'unsafe pruning')
        rng = Random(digest([name, draw['seed'], 'budget']))
        by_pair = []
        k = panel['width']
        for (r, t), ids in sorted(groups.items()):
            hits = Counter()
            for _ in range(128):
                rng.shuffle(ids)
                for arm in names:
                    paid = 0
                    trace = traces[arm]['trace'][name]
                    for i in ids:
                        paid += trace[i][1]
                        if trace[i][2]:
                            hits[arm] += int(paid <= 24*(1 << k))
                            break
            by_pair.append([r, t, len(ids), sum(bool(traces['direct']['trace'][name][i][2])
                            for i in ids), [hits[a] for a in names]])
        require(by_pair == panel['by_pair'] and panel['tasks'] == 128*len(groups), 'paired budget')
        for j, arm in enumerate(names):
            trace, entry = traces[arm]['trace'][name], panel['arms'][arm]
            require(entry['trace'] == digest(trace) and entry['work'] == sum(v[1] for v in trace)
                    and entry['solved'] == sum(row[-1][j] for row in by_pair), 'accounting')
        best = panel['arms']['compiled']
        require(best['beyond_leaves'] == sorted(map(list, accepted-base)) and
                best['beyond_history'] == sorted(map(list, accepted-prior)), 'family claim')
        result[name] = dict(verified=len(paths), accepted=counts['0'], endpoint=counts['1'],
                            coverage=counts['2'], decisions=len(paths)*len(names),
                            assignments=panel['tasks']*len(names))
        print(name, result[name], flush=True)
    return dict(summary=digest(summary), development=len(train), panels=result, premises=len(leaves()),
                audit_sources={s: sha256((HERE/s).read_bytes()).hexdigest()
                               for s in ('audit.py', 'review.cpp')})


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, default=OUT)
    dest = ap.parse_args().out
    record(dest/'audit.json', audit(dest), (dest/'audit.json').exists())
