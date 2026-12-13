"""Verify Study 7 archives, including calibration, placement, witnesses and sampled trajectories."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from ..codes.truth import REPS, verify
from ..discovery.independent import solve
from .bank import split
from .experiment import BUDGETS, GROUPS, N, POLICIES, STARTS, problems, summary
from .policy import ARMS, EXPERT, STRONG, canonical, deploy, fresh, key, require, slate, change
from .run import load, stream, validate


def verify_block(block, rows, graphs, oracle, programs, groups):
    require(canonical(block['rows']) == canonical(rows) and
            canonical(block['graph']) == canonical(graphs), 'task reconstruction')
    observed = {}
    counts = Counter()
    for u, v, word, first in block['hits']:
        require(0 <= u < len(programs) and 0 <= v < len(rows)
                and (u, v) not in observed, 'hit location')
        k, r, s, _, limit = rows[v]
        require(4 <= first <= limit and type(word) is int and word >= 0, 'hit range')
        if k == 0:
            require(word < 32768 and oracle[r, word] == 0, 'nonoptimal cut')
        else:
            verify(k, word << 1, r, s)
        observed[u, v] = (word, first)
        counts[programs[u]] += 1
    result = {}
    for start in STARTS:
        totals = {a: sum(counts[c['selected'][a]] for c in groups[start]) for a in POLICIES}
        require(totals == block['totals'][start], 'score mismatch')
        result[start] = [100*totals[a]/(len(rows)*GROUPS) for a in POLICIES]
    return observed, result


def inspect(args):
    fit_seed, test_seed, fit, record = args
    i = fit['i']
    require(i == record['i'], 'unpaired run')
    parts = split(key(key('study7-fit', fit_seed, i), 'families'))
    require(parts == fit['split'] and len(fit['history']) == 8, 'bad training record')
    excluded = set(parts['train'] + parts['adapt'])
    require(len(excluded) == 24 and excluded.isdisjoint(parts['held']), 'family overlap')
    root = key('study7-test', test_seed, i)
    groups = record['groups']
    require(set(groups) == set(STARTS), 'start strata')
    for start, group in groups.items():
        require(len(group) == GROUPS, 'class count')
        for j, log in enumerate(group):
            seed = key(root, 'cal', j)
            chosen = log['selected']
            parent = chosen['unedited']
            pool = STRONG if start == 'strong' else fresh(key(seed, 'pupils'))
            require(parent in pool and chosen['expert'] == EXPERT, 'starting program')
            deck = {change(parent, *pair) for pair in slate(parent, key(seed, 'slate'))}
            require(len(deck) == 64 and all(chosen[a] in deck | {parent} for a in ARMS), 'invalid edit')
            require(log == deploy(fit['weights'], parts['adapt'], seed, start == 'strong'),
                    'calibration replay')
    programs = sorted({p for g in groups.values() for c in g for p in c['selected'].values()})
    require(programs == record['programs'], 'solver inventory')
    checks = Counter()
    scores = {}
    for name, rows, oracle, graphs in problems(parts, root):
        require(not any(k and REPS[r] in excluded for k, r, *_ in rows), 'leaked test')
        hits, scores[name] = verify_block(record['blocks'][name], rows, graphs, oracle, programs, groups)
        k = rows[0][0]
        checks['program_episodes'] += len(rows)*len(programs)
        checks['successes_' + str(k)] += len(hits)
        if name == 'graphs' or name == f'{k}/{BUDGETS[i%3]}':
            u, v = i % len(programs), i % len(rows)
            cost, word, first = solve(programs[u], rows[v], graphs)
            require(hits.get((u, v)) == ((word, first) if cost == 0 else None), 'scalar replay')
            checks['scalar_checks'] += 1
    require(set(record['blocks']) == set(scores), 'extra block')
    return checks, scores


def audit(out, jobs):
    fit, test = (validate(out, stage) for stage in ('fit', 'test'))
    require(fit['seed'] != test['seed'] and
            load(out/'test-seed.json')['fit'] == fit['hash'], 'seed sequencing')
    totals = Counter()
    scores = []
    data = zip(stream(out, 'fit'), stream(out, 'test'), strict=True)
    args = ((fit['seed'], test['seed'], a, b) for a, b in data)
    with ProcessPoolExecutor(jobs) as pool:
        for counts, row in pool.map(inspect, args):
            totals.update(counts)
            scores.append(row)
            if len(scores) % 256 == 0:
                print('checked', len(scores), flush=True)
    require(len(scores) == N and summary(scores) == load(out/'summary.json'), 'statistical summary')
    return dict(runs=N, **totals)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--jobs', type=int, default=4)
    opts = parser.parse_args()
    print('PASS', audit(opts.out, opts.jobs))
