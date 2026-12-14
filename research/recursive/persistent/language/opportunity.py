"""After-run diagnostic on practice only. Do today's best probes make better descendants?"""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from random import Random
from types import SimpleNamespace

from ..library import digest, require
from .algebra import rotate
from .environment import OUT, training, seed
from .search import ADMIT, KEEP, MUTANTS, propose
from .study import entries, read, write
from .vm import evaluate


def best(values):
    return tuple(sorted(sorted(range(len(values)), key=lambda i: -values[i])[:ADMIT]))


def continuations(record, stats):
    """Change just one choice on C's actual history. Rebuild the next eight mutants."""
    root = record['root']
    part = record['arms']['C']
    events = part['events']
    for j, e in enumerate(events[:-1]):
        stats['decisions'] += 1
        following = events[j+1]
        g = j+2
        rows = training(root, g)
        n = len(e['proposals'])
        scores = [x[0] for x in e['slate']['scores']] if n else []
        choices = list(combinations(range(n), min(n, ADMIT)))
        fixed = tuple(e['picks'])
        pool = e['pool']
        require(following['programs'][:KEEP] == pool, 'parents changed')
        parent = max(len(r['hits']) for r in following['results'][:KEEP])
        old = part['snapshots'][j]['library']['definitions']

        def entry(body):
            return [[rotate(b, s) for b in body['expansion']] for s in range(4)]

        images = {k: entry(body) for k, body in old}
        options = [entry(b['body']) for b in e['proposals']]
        codes = {}
        for choice in choices:
            lib = SimpleNamespace(images=images.copy())
            for i in choice:
                if scores[i]:
                    lib.images[digest(e['proposals'][i]['body'])] = options[i]
            codes[choice] = [tuple(propose(pool, lib, 'C', Random(seed(root, g, 'mutate', k)),
                                            Counter())) for k in range(MUTANTS)]
        reference = following['programs'][KEEP:KEEP+MUTANTS]
        require([list(p) for p in codes[fixed]] == reference, 'proposer drift')
        unique = list(dict.fromkeys(v for group in codes.values() for v in group))
        results = evaluate([list(p) for p in unique], rows)
        stats['evaluated_programs'] += len(unique)
        stats['alternatives'] += len(choices)
        by_code = dict(zip(unique, results, strict=True))
        require([by_code[p] for p in codes[fixed]] == following['results'][KEEP:KEEP+MUTANTS],
                'baseline mismatch')
        # Before the next round mines or probes, how good is its best program?
        quality = {key: max([parent]+[len(by_code[p]['hits']) for p in group])
                   for key, group in codes.items()}
        myopic = best(scores)
        stats['fixed_next'] += quality[fixed]
        stats['probe_best_next'] += quality[myopic]
        stats['oracle_next'] += max(quality.values())
        stats['fixed_now'] += sum(scores[i] for i in fixed)
        stats['probe_best_now'] += sum(scores[i] for i in myopic)
        stats['room'] += int(max(quality.values()) > quality[fixed])
        stats['probe_helps'] += int(quality[myopic] > quality[fixed])
        stats['probe_hurts'] += int(quality[myopic] < quality[fixed])
        stats['decisions_with_choice'] += int(n > ADMIT)


def crossfit(slates):
    """Estimate first-moment rewards for each slot by mask pattern on other runs."""
    totals = defaultdict(Counter)
    for group in slates:
        for x in group:
            if x:
                key = (x['count'], *x['masks'])
                for k, pair in enumerate(x['scores']):
                    totals[key][k] += pair[0]
    out = Counter()
    for group in slates:
        own = defaultdict(Counter)
        for x in group:
            if x:
                key = (x['count'], *x['masks'])
                for k, pair in enumerate(x['scores']):
                    own[key][k] += pair[0]
        for x in group:
            if not x:
                continue
            key = (x['count'], *x['masks'])
            observed = [pair[0] for pair in x['scores']]
            fits = [totals[key][k] for k in range(len(observed))]
            other = [v-own[key][k] for k, v in enumerate(fits)]
            out['held_run'] += sum(observed[k] for k in best(other))
            out['fit_all'] += sum(observed[k] for k in best(fits))
            out['fixed'] += sum(observed[:ADMIT])
            out['oracle'] += sum(observed[k] for k in best(observed))
    out['patterns'] = len(totals)
    return dict(out)


def diagnostic(out):
    stats = Counter()
    slates = []
    for record in entries(out/'fit.jsonl.gz'):
        continuations(record, stats)
        slates.append([e['slate'] for e in record['arms']['C']['events']])
    return dict(continuations=dict(stats), predictability=crossfit(slates))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--save', action='store_true')
    args = parser.parse_args()
    result = diagnostic(args.out)
    path = args.out/'opportunity.json'
    if args.save:
        write(path, result)
    else:
        require(result == read(path), 'diagnostic drift')
    print(result)
