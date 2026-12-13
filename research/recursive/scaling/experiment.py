"""Paired frozen editor assessment. Only the calibration rows choose edits."""
from hashlib import sha256

import numpy as np

from ..codes.truth import verify
from .bank import banks, episodes
from .native import evaluate
from .policy import ARMS, deploy, graph_suite, key, require

N = 1024
WIDTHS = (4, 5, 6)
BUDGETS = (96, 256, 512)
STARTS = ('random', 'strong')
POLICIES = (*ARMS, 'unedited', 'expert')
GROUPS = 12


def problems(split, root):
    shared, _, unmatched = banks()
    main = episodes(shared, split['held'], 8, key(root, 'common'))
    for width in WIDTHS:
        for n in BUDGETS:
            yield f'{width}/{n}', [(width, *p, n) for p in main], None, []
    # Do not fill empty cells from a training or calibration family.
    excluded = set(split['train'] + split['adapt'])
    for width in WIDTHS:
        families = sorted(set(unmatched[width])-excluded)
        if families:
            draws = episodes(unmatched[width], families, 2, key(root, 'extra', width))
            yield f'extra/{width}', [(width, *p, 256) for p in draws], None, []
    yield 'graphs', *graph_suite(key(root, 'graphs'), 16, 96)


def selected(groups):
    return {start: {arm: [c['selected'][arm] for c in groups[start]] for arm in POLICIES}
            for start in STARTS}


def check_hit(rows, graphs, v, word, first):
    k, r, s, _, n = rows[v]
    require(type(first) == type(word) == int and 4 <= first <= n and word >= 0, 'bad hit')
    if k:
        verify(k, word*2, r, s)
    else:
        edges, optimum = graphs[r]
        require(word < 32768 and sum(w for a, b, w in edges
                                    if ((word*2 >> a) ^ (word*2 >> b)) & 1) == optimum, 'bad cut')


def test(args):
    fit, seed = args
    root = key('study7-test', seed, fit['i'])
    groups = {start: [deploy(fit['weights'], fit['split']['adapt'], key(root, 'cal', j),
                             start == 'strong') for j in range(GROUPS)] for start in STARTS}
    codes = selected(groups)
    programs = sorted({p for mapping in codes.values() for ps in mapping.values() for p in ps})
    blocks = {}
    for name, rows, oracle, graphs in problems(fit['split'], root):
        out = evaluate(programs, rows, oracle)
        success = out[:, :, 0] == 0
        require(np.array_equal(success, out[:, :, 2] > 0), 'first-hit mismatch')
        counts = dict(zip(programs, success.sum(axis=1).tolist(), strict=True))
        totals = {start: {arm: sum(counts[p] for p in codes[start][arm]) for arm in POLICIES}
                  for start in STARTS}
        hits = []
        for u, v in zip(*np.where(success)):
            word, first = out[u, v, 1:].tolist()
            check_hit(rows, graphs, v, word, first)
            hits.append([int(u), int(v), word, first])
        blocks[name] = dict(rows=rows, graph=graphs, totals=totals, hits=hits,
                            trace=sha256(out.astype('<u8').tobytes()).hexdigest())
    return dict(i=fit['i'], groups=groups, programs=programs, blocks=blocks)


def scores(record):
    return {name: {start: [100*cell['totals'][start][arm]/(GROUPS*len(cell['rows']))
                           for arm in POLICIES] for start in STARTS}
            for name, cell in record['blocks'].items()}


def summary(records):
    require(len(records) == N, 'run count')
    cells = {}
    for name in sorted(set().union(*(row.keys() for row in records))):
        data = np.array([[row[name][start] for start in STARTS] for row in records if name in row])
        means = {start: dict(zip(POLICIES, values.tolist(), strict=True))
                 for start, values in zip(STARTS, data.mean(axis=0), strict=True)}
        means['pooled'] = dict(zip(POLICIES, data.mean(axis=(0, 1)).tolist(), strict=True))
        cells[name] = dict(runs=len(data), mean_pct=means)
    tests = {}
    for n in BUDGETS:
        # Pool the two equally sized starting strata within each paired run.
        def delta(width):
            key_ = f'{width}/{n}'
            return np.array([sum(row[key_][s][0]-row[key_][s][1] for s in STARTS)/2
                             for row in records])
        six = delta(6)
        tests[f'six/{n}'] = six
        tests[f'six_minus_four/{n}'] = six - delta(4)
    return dict(runs=N, cells=cells, **inference(tests))


def inference(tests):
    values = np.stack(list(tests.values()), axis=1)
    rng = np.random.default_rng(7001)
    samples = np.empty((20000, len(tests)))
    for j in range(0, 20000, 100):
        ids = rng.integers(len(values), size=(100, len(values)), dtype=np.int32)
        samples[j:j+100] = values[ids].mean(axis=1)
    tail = 2.5/len(tests)
    bounds = np.percentile(samples, [tail, 100-tail], axis=0).T
    contrasts = {}
    for (name, d), (lo, hi) in zip(tests.items(), bounds.tolist(), strict=True):
        contrasts[name] = dict(pp=float(d.mean()), interval=[lo, hi],
                               wins=int((d > 1e-9).sum()), ties=int((abs(d) <= 1e-9).sum()),
                               losses=int((d < -1e-9).sum()), positive=lo > 0)
    decision = {}
    for n in BUDGETS:
        pair = [contrasts[f'{tag}/{n}'] for tag in ('six', 'six_minus_four')]
        decision[str(n)] = dict(scaling=all(v['positive'] for v in pair),
                                useful=all(v['positive'] and v['pp'] >= 0.25 for v in pair))
    return dict(level=100-2*tail, contrasts=contrasts, decisions=decision,
                consistent_scaling=all(t['scaling'] for t in decision.values()))
