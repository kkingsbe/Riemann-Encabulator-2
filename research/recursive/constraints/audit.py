"""Check every test query and replay the checkpoint, decisions and cost ledger."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np

from ..codes.truth import REPS
from ..scaling.policy import digest, key, require
from ..structural.audit import independent, scalar
from .domain import HERE, RESERVE, WIDTH, earlier, menu, panels, tasks
from .experiment import N, PANELS, PRIMARY, scores, summary
from .policy import ARMS, priorities, problems, split
from .reference import rebuild, verify
from .run import load, save, stream, validate
from .synthesis import PROGRAMS, budget, predictions


@lru_cache(100000)
def reconstruct(k, pair, item):
    if k < 8:
        report, table = scalar(k, pair, item)
    else:
        table = rebuild(item)
        report = independent(k, *pair, table)
        if not report[0]:
            verify(pair, table)
    return report[0], table


def trace(k, pair, items, chosen, record):
    log, proof = record
    require([j for j, _ in log] == list(chosen) and len(set(chosen)) == 3, 'invalid positions')
    first = hits = 0
    for j, score in log:
        value, table = reconstruct(k, pair, items[j])
        require(value == score, 'residual drift')
        if not value:
            first = first or table
            hits += 1
    require(first == proof, 'wrong first witness')
    return hits


def inspect(job):
    fit, test, training, master = job
    i, groups = fit['i'], fit['groups']
    require(i == test['i'] and groups == split(key(key(training, i), 'split')), 'assignment')
    families = sum(groups.values(), [])
    require(len(set(families)) == len(families) == 35 and not set(families).intersection(RESERVE),
            'training contamination')
    model, methods = fit['model'], fit['methods']
    info = model['induction']
    program = tuple(info['program'])
    require(info['coverage'][PROGRAMS.index(program)] == info['covered'] == max(info['coverage']),
            'program selection')
    require(fit['programs']['learned'] == list(program), 'wrong program')
    require(digest(methods['learned']) == fit['restored'] and digest(methods['static']) == fit['removed'],
            'intervention drift')
    counts = Counter(runs=1, fit_checks=model['menus']*25+info['count'],
                     induction_checks=info['count'], failed=info['failed'], certified=info['covered'],
                     tune_checks=len(problems('wide', groups['tune']))*24,
                     guard_checks=len(problems('wide', groups['guard']))*3)
    require(model['menus'] == 8*sum(len(problems(p, groups['fit'])) for p in ('main', 'wide')), 'fit')
    for arm in ARMS[:-1]:
        m = methods[arm]
        v = min(range(8), key=lambda j: (-m['slate'][j][0], m['slate'][j][1], j))
        expected = arm not in fit['programs'] or m['guard'][0] >= methods['static']['guard'][0]
        fixed = model['fixed'][v] if arm == 'fixed' else [0, 1, 2] if arm == 'combined' else []
        spec = [v, fit['programs'].get(arm, []), fixed] if expected else methods['static']['spec']
        require(v == m['winner'] and m['accepted'] == expected and m['spec'] == spec, 'selection')
        counts[arm+'_fallback'] += int(not expected)
    counts['changed_variant'] = int(methods['static']['winner'] != methods['learned']['winner'])
    require(methods['masked']['spec'] == [methods['learned']['spec'][0], [], []], 'unmatched mask')
    weights = np.asarray(model['weights'], dtype=np.int64)
    for panel in PANELS:
        k = WIDTH[panel]
        rows = test['panels'][panel]
        require([tuple(z[:2]) for z in rows] == list(tasks(panel, groups['held'])), 'test population')
        counts[panel+'_tasks'] += len(rows)
        for r, t, outputs, fourth in rows:
            pair = r, t
            tape = key(master, i, panel, pair) if panel in PRIMARY else 0
            orders = {}
            for arm, record in zip(ARMS, outputs, strict=True):
                v, tests, fixed = methods[arm]['spec']
                items = menu(panel, pair, v, tape)
                if v not in orders:
                    orders[v] = priorities(panel, pair, v, weights, tape)
                def blocked(j):
                    return len(items[j]) == 2 and any(predictions(*items[j])[h] for h in tests)
                ranking = fixed or orders[v]
                kept = [j for j in ranking if not blocked(j)]
                if len(kept) < 3:
                    kept.extend(j for j in ranking if blocked(j))
                counts['hits'] += trace(k, pair, items, kept[:3], record)
                counts['attempts'] += 3
            v = methods['static']['spec'][0]
            j, value, proof = fourth
            require(orders[v][3] == j, 'extra call')
            loss, table = reconstruct(k, pair, menu(panel, pair, v, tape)[j])
            require(loss == value and proof == (0 if loss else table), 'extra result')
            counts['extra_checks'] += 1
            counts['extra_hits'] += int(loss == 0)
            require(not outputs[-1][1] or outputs[0][1], 'same-list harm')
            counts[panel+'_rescues'] += int(bool(outputs[0][1]) and not outputs[-1][1])
            if panel == 'transfer':
                for j, arm in enumerate(ARMS):
                    counts[f'pair_{r}_{t}_{arm}'] += int(bool(outputs[j][1]))
    return counts, scores(test)


def audit(out, jobs):
    fit, test = (validate(out, s) for s in ('fit', 'test'))
    require(fit['seed'] != test['seed'], 'seed collision')
    require(set(panels()['transfer']).isdisjoint(earlier()), 'seen transfer')
    cert = load(HERE/'certificates.json')['rows']
    for r, t, recipe in cert:
        verify((r, t), rebuild(tuple(recipe)))
    require({(r, t) for r, t, _ in cert if (r, t) not in earlier()} == set(panels()['transfer']),
            'missing transfer pair')
    inputs = ((a, b, fit['seed'], test['seed']) for a, b in
              zip(stream(out, 'fit'), stream(out, 'test'), strict=True))
    counts, records = Counter(), []
    with ProcessPoolExecutor(jobs) as pool:
        for stats, result in pool.map(inspect, inputs, chunksize=8):
            counts.update(stats)
            records.append(result)
    require(counts['runs'] == N and summary(records) == load(out/'summary.json'), 'statistics')
    pair_log = [[r, t, {a: counts.pop(f'pair_{r}_{t}_{a}') for a in ARMS}]
                for r, t in panels()['transfer']]
    checks = counts['fit_checks']+counts['tune_checks']+counts['guard_checks']+counts['extra_checks']*3
    lists = ((counts['fit_checks']-counts['induction_checks'])//25
             + (counts['tune_checks']+counts['guard_checks'])//3+counts['extra_checks'])
    common = budget()
    counts.update(checks_per_arm=checks, certificates=len(cert),
                  predicate_intersection_cap_per_arm=common['intersections_per_join']*(
                      counts['induction_checks']+25*lists))
    return dict(counts=dict(counts), pairs=pair_log, compilation=common)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--jobs', type=int, default=6)
    args = parser.parse_args()
    result = audit(args.out, args.jobs)
    path = args.out/'audit.json'
    if path.exists():
        require(load(path) == result, 'audit drift')
    else:
        save(path, result)
    print('PASS', result['counts'])
