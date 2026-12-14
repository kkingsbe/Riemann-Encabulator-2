"""Post-run check. Does the extra outside substitution account for the deficit?"""
import argparse
from collections import Counter
from pathlib import Path
from random import Random
from statistics import mean

from ..language.algebra import LIMIT
from ..language.environment import seed
from ..language.search import propose
from ..language.study import entries, interval, read, write
from ..language.vm import evaluate
from ..library import digest, require
from .environment import OUT, panel
from .search import FLAT


def study_run(fit, test, tape):
    root = fit['root']
    stats = Counter()
    events = fit['arms']['D']['events']
    transfers = test['arms']['D']['transfers']
    for e, trials in zip(events[:-1], transfers, strict=True):
        k = e['pick']
        if k is None:
            continue
        g = e['generation']+1
        plan = e['plans'][k]
        for j, trial in enumerate(trials):
            rows = panel(root, 'validation', [tape, 'transfer', g, j])
            require(digest(rows) == trial['tasks'], 'different tasks')
            original = trial['results'][2*k:2*k+2]
            if j < 2:
                parent, at = plan['parent'], plan['at']
            else:
                rng = Random(seed(root, g, 'move', j))
                parent = rng.choice(e['pool'])
                at = min(rng.randrange(len(parent)+1), LIMIT-len(plan['word']))
            unedited = [(parent[:at]+plan[x]+parent[at:])[:LIMIT] for x in ('word', 'copy')]
            control = propose(e['pool'], FLAT, 'B', Random(seed(root, g, 'probe', j)), Counter())
            result = evaluate(unedited+[control], rows)
            a, b, c, d, ordinary = [len(r['hits']) for r in original+result]
            stats.update(dict(tries=len(rows), edited=a, edited_copy=b, plain=c,
                              plain_copy=d, ordinary=ordinary, cost_of_edit=c-a,
                              copy_cost_of_edit=d-b, plain_gain=c-d, vs_ordinary=c-ordinary))
    return stats


def run(out):
    folder = out/'development'
    tape = read(folder/'evaluation.json')['seed']
    pairs = zip(entries(folder/'fit.jsonl.gz'), entries(folder/'scores.jsonl.gz'), strict=True)
    series = [study_run(f, t, tape) for f, t in pairs]
    totals = Counter()
    for r in series:
        totals.update(r)
    prior = read(out/'withdrawals.json')['totals']
    require([totals[k] for k in ('edited', 'edited_copy', 'ordinary')] ==
            [prior[k] for k in ('named', 'copy', 'ordinary')], 'withdrawal comparison drift')
    contrasts = {}
    for k in ('cost_of_edit', 'copy_cost_of_edit', 'plain_gain', 'vs_ordinary'):
        values = [s[k] for s in series]
        contrasts[k] = dict(delta=mean(values), interval=interval(values))
    return dict(totals=dict(totals), effects=contrasts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--save', action='store_true')
    a = parser.parse_args()
    evidence = run(a.out)
    target = a.out/'edits.json'
    if a.save:
        write(target, evidence)
    else:
        require(read(target) == evidence, 'edit check drift')
    print(evidence)
