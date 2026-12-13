"""Reconstruct the queried candidates and independently score hits and failures."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from random import Random

from ..codes.truth import verify
from ..discovery.independent import loss
from ..routing.policy import pairs, split
from ..routing.reference import reconstruct, trajectory
from ..scaling.policy import digest, key, require
from .experiment import N, REPEATS, extra, scores, summary
from .policy import ARMS
from .proposals import BUDGET, menu
from .ranker import selector
from .run import load, save, stream, validate


@lru_cache(100000)
def scalar(k, pair, recipe):
    f = reconstruct(k, recipe)
    cost = loss(k, *pair, f >> 1)
    if cost == 0:
        verify(k, f, *pair)
    return cost, f


def trace(k, pair, arm, spec, record, aligned=False):
    variant, model = spec
    choose = selector(arm, model, k, pair)
    proposals = menu(k, pair, variant, aligned)
    log, proof = record
    require(len(log) == BUDGET and len(set(j for j, _ in log)) == BUDGET, 'repeated or missing slot')
    first = 0
    for step, (j, value) in enumerate(log):
        require(j == choose(log[:step]) and 0 <= j < 25, 'out-of-policy action')
        cost, f = scalar(k, pair, proposals[j])
        require(value == cost, 'wrong verifier feedback')
        if value == 0 and not first:
            first = f
    require(first == proof, 'wrong first proof')


def inspect(job):
    fit, test, fit_seed, test_seed = job
    i = fit['i']
    counts = Counter()
    groups = fit['groups']
    require(i == test['i'] and groups == split(key(key(fit_seed, i), 'split')), 'split drift')
    require(len(set().union(*groups.values(), extra())) == 38, 'family overlap')
    methods = fit['methods']
    require(digest(methods['adaptive']) == fit['restored'], 'restoration failed')
    for arm, accepted in zip(ARMS, test['deployed'], strict=True):
        m = methods[arm]
        v, model = m['spec']
        expected = methods['adaptive']['spec'][0] if arm == 'masked' else min(
            range(8), key=lambda j: (-m['slate'][j][0], m['slate'][j][1], j))
        require(v == expected and model == fit['models'][v]['fixed' if arm == 'masked' else arm],
                'not the selected checkpoint')
        require(accepted == m['accepted'] == (m['guard'][0] > m['guard'][1]), 'changed gate')
    counts['retuned_menu'] = methods['adaptive']['spec'][0] != methods['fixed']['spec'][0]
    counts['changed_gate'] = methods['adaptive']['accepted'] != methods['fixed']['accepted']
    for stage in ('fit', 'tune', 'guard'):
        counts[stage+'_pairs'] = len(pairs(6, groups[stage]))
    for k in (6, 7):
        tasks = pairs(k, set(groups['held']) | (extra() if k == 7 else set()))
        block = test['panels'][str(k)]
        require(tasks == [(row[0], row[1]) for row in block], 'panel or task drift')
        rng = Random(key(test_seed, i, k))
        sample = key('trajectory', i, k) % len(tasks)
        for index, row in enumerate(block):
            r, t, originals, *streams = row
            require(len(originals) == REPEATS and len(streams) == k-5, 'unmatched tapes or panels')
            counts[f'expert_{k}'] += len(originals)
            for j, record in enumerate(originals):
                residual, table, first = record
                seed = rng.getrandbits(64)
                require((residual == 0 and 4 <= first <= 512) or
                        (residual > 0 and first == 0), 'expert first hit')
                if first:
                    verify(k, table, r, t)
                    counts['expert_witnesses'] += 1
                if i % 4 == 0 and index == sample and j == i % REPEATS:
                    require(trajectory(k, r, t, seed) == record, 'expert trajectory')
                    counts['trajectories'] += 1
            for aligned, outputs in enumerate(streams):
                panel = 'aligned' if aligned else ('wide' if k == 7 else 'main')
                counts[panel+'_pairs'] += 1
                for arm, result in zip(ARMS, outputs, strict=True):
                    trace(k, (r, t), arm, methods[arm]['spec'], result, bool(aligned))
                    counts['proposals'] += BUDGET
                    counts['hits'] += sum(value == 0 for _, value in result[0])
                learned, _, masked = outputs[:3]
                require(learned[0][0] == masked[0][0], 'unmatched opening')
                if learned[0][0][1]:
                    counts[panel+'_first_failed'] += 1
                    counts[panel+'_changed_second'] += learned[0][1][0] != masked[0][1][0]
                    counts[panel+'_rescued'] += bool(learned[1]) and not masked[1]
                    counts[panel+'_lost'] += bool(masked[1]) and not learned[1]
    return counts, scores(test)


def audit(out, jobs):
    develop, assess = (validate(out, phase) for phase in ('fit', 'test'))
    require(develop['seed'] != assess['seed'], 'seed collision')
    jobs_in = ((a, b, develop['seed'], assess['seed']) for a, b in
               zip(stream(out, 'fit'), stream(out, 'test'), strict=True))
    stats = Counter()
    rows = []
    with ProcessPoolExecutor(jobs) as pool:
        for result, row in pool.map(inspect, jobs_in, chunksize=8):
            stats.update(result)
            rows.append(row)
    require(len(rows) == N and summary(rows) == load(out/'summary.json'), 'statistics drift')
    stats['runs'] = N
    train = stats['fit_pairs']*8*25 + stats['tune_pairs']*8*3
    six = stats['guard_pairs']*4 + stats['expert_6']
    seven = stats['expert_7']
    stats['six_calls_per_arm'] = train + six*512
    stats['seven_calls_per_arm'] = seven*512
    stats['lookup_cap_per_arm'] = 6*((train + six*3)*64 + seven*3*128)
    stats['parent_calls'] = (six+seven)*512
    stats['extra_aligned_calls_per_arm'] = seven*512
    return dict(stats)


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
    print('PASS', result)
