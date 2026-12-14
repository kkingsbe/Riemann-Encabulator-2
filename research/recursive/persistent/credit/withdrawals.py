"""After-run analysis. Withdraw every deployed D instruction separately on development."""
import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path
from statistics import mean

from ..language.engine import export
from ..language.environment import ROUNDS
from ..language.study import entries, interval, measure, read, write
from ..language.vm import evaluate
from ..library import digest, require
from .environment import OUT, panel
from .search import Search


def rebuild(prefix, original, j, tasks):
    job = deepcopy(prefix)
    key = original['admissions'][0]['key']
    job.cut = [j+1, key]
    event = job.step()
    require(event['admissions'][0]['withdrawn'] and event['pool'] == original['pool'],
            'not the same decision')
    path = [event]
    following = job.step()
    path.append(following)
    require(following['used'] is None, 'not withdrawn')
    after = measure(export(job), tasks, 0, set())[0]['solved']
    for _ in range(ROUNDS-j-2):
        path.append(job.step())
    last = measure(export(job), tasks, 0, set())[0]['solved']
    return following, after, last, key in job.lib.records, digest(path)


def contrasts(record, scored, tape):
    root = record['root']
    obj = Search(root, 'D')
    actual = record['arms']['D']['events']
    tests = scored['arms']['D']
    tasks = scored['tasks']
    stats, cuts = Counter(), []
    for j, original in enumerate(actual[:-1]):
        if original['admissions']:
            k = original['pick']
            previous = actual[j+1]
            other, after, last, again, seal = rebuild(obj, original, j, tasks)
            require(previous['programs'][:12] == other['programs'][:12], 'ordinary edits differ')
            stats['withdrawals'] += 1
            stats['rediscovered'] += int(again)
            stats['changed_next'] += int(previous['pool'][0] != other['pool'][0])
            stats['inserted_champion'] += int(previous['pool'][0] in previous['programs'][12:16]
                                               and previous['pool'][0] not in previous['programs'][:12])
            stats['inserted_survived'] += int(any(p in previous['programs'][12:16]
                                                 and p not in previous['programs'][:12]
                                                 for p in previous['pool']))
            # The same four evaluations, changing only the inserted option to a B proposal.
            # Aggregate contrasts within each paired root.
            for m, trial in enumerate(tests['transfers'][j]):
                rows = panel(root, 'validation', [tape, 'transfer', j+2, m])
                require(digest(rows) == trial['tasks'], 'tape mismatch')
                code = trial['programs'][2*k]
                require(code == previous['programs'][12+m], 'wrong descendant')
                control = other['programs'][12+m]
                treatment, copy = trial['results'][2*k:2*k+2]
                ordinary = evaluate([control], rows)[0]
                a, b, c = [len(r['hits']) for r in (treatment, copy, ordinary)]
                stats['named'] += a
                stats['copy'] += b
                stats['ordinary'] += c
                stats['copy_gain'] += a-b
                stats['ordinary_gain'] += a-c
                stats['at_site' if m < 2 else 'relocated'] += a-c
            next_diff = tests['scores'][j+2]['solved']-after
            final_diff = tests['scores'][-1]['solved']-last
            stats['next'] += next_diff
            stats['last'] += final_diff
            stats['better' if final_diff > 0 else 'worse' if final_diff < 0 else 'equal'] += 1
            cuts.append([j+1, original['admissions'][0]['key'], next_diff, final_diff, seal])
        require(obj.step() == original, 'prefix drift')
    return stats, cuts


def run(out):
    folder = out/'development'
    tape = read(folder/'evaluation.json')['seed']
    series, cuts, totals = [], [], Counter()
    for fit, test in zip(entries(folder/'fit.jsonl.gz'), entries(folder/'scores.jsonl.gz'), strict=True):
        stats, row = contrasts(fit, test, tape)
        series.append(stats)
        totals.update(stats)
        cuts.append(row)
    effects = {}
    for key in ('copy_gain', 'ordinary_gain', 'at_site', 'relocated', 'next', 'last'):
        values = [s[key] for s in series]
        effects[key] = dict(delta=mean(values), interval=interval(values))
    reference = read(folder/'summary.json')['prediction']['D']['totals']
    require(totals['copy_gain'] == reference['actual'] and totals['withdrawals'] == reference['taken'],
            'diagnostic disagrees with observed deployments')
    return dict(totals=dict(totals), effects=effects, paths=digest(cuts))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--save', action='store_true')
    a = parser.parse_args()
    evidence = run(a.out)
    target = a.out/'withdrawals.json'
    if a.save:
        write(target, evidence)
    else:
        require(read(target) == evidence, 'withdrawal drift')
    print(evidence)
