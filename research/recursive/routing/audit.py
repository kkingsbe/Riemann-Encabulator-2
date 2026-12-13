"""Check provenance, interventions, proofs, scores, sampled trajectories and costs."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from random import Random

from ..codes.truth import REPS, verify
from ..scaling.policy import digest, key, require
from .catalogue import HERE, apply, lemmas
from .experiment import N, REPEATS, exclusive, scores, summary
from .policy import ARMS, NAMES, action_for, pairs, plan, split
from .reference import reconstruct, trajectory
from .run import load, save, stream, validate


@lru_cache(50000)
def confirmed(k, r, t, recipe, f):
    require(apply(k, r, t, recipe) == f and reconstruct(k, recipe) == f, 'derivation drift')
    return verify(k, f, r, t)


def check_proof(k, r, t, action, variant, memory, tail):
    first, f, cost = tail
    candidates = plan(k, r, t, action, variant, memory)
    require(len(candidates) in (0, 25), 'budget drift')
    if first:
        require(488 <= first <= 512 and cost == 0 and len(candidates) == 25, 'bad proof slot')
        confirmed(k, r, t, candidates[first-488], f)
    else:
        require(f == 0 and cost > 0 and (cost == 999) == (not candidates), 'bad miss')
    return int(bool(first))


def inspect(args):
    fit, test, seed, held = args
    i = fit['i']
    groups, methods = fit['groups'], fit['methods']
    require(test['i'] == i and groups == split(key(key(seed, i), 'split')), 'split drift')
    require(len(set().union(*groups.values())) == 34, 'source overlap')
    require(test['deployed'] == [methods[a]['accepted'] for a in ARMS], 'validation gate changed')
    counts = Counter()
    for name, blocked in [('learned', 'blocked'), ('flexible', 'constant')]:
        m, base = methods[name], methods[blocked]
        require(digest(m) == fit['restored'][name], 'restoration')
        require(base['model'][0] == -1, 'failed intervention')
        j, cut, low, high = m['model']
        if j >= 0:
            counts[name+'_splits'] += 1
            counts['feature '+NAMES[j]] += 1
            counts[f'rule {NAMES[j]} < {cut} {low} else {high}'] += 1
        else:
            require(m == base, 'block should tie on constant rule')
        counts[name+'_reordered'] += m['variant'] != base['variant']
        counts[name+'_changed_guard'] += m['accepted'] != base['accepted']
    for m in methods.values():
        require(len(m['slate']) == 8, 'wrong tuning budget')
        winner = min(range(8), key=lambda j: (-m['slate'][j][0], m['slate'][j][1]))
        require(m['variant'] == winner and m['accepted'] == (m['guard'][0] > m['guard'][1]),
                'winner or gate drift')
    require([(r, t) for r, t, _ in fit['observations']] == pairs(6, groups['fit']), 'training leakage')
    for r, t, labels in fit['observations']:
        for a, result in labels.items():
            counts['development_witnesses'] += check_proof(6, r, t, a, 0, 0, result)
    counts['training_pairs'] += len(fit['observations'])
    counts['tuning_pairs'] += len(pairs(6, groups['tune']))
    counts['guard_episodes'] += 4*len(pairs(6, groups['guard']))

    for k in (6, 7):
        panel = test['blocks'][str(k)]
        families = set(groups['held']) | (exclusive() if k == 7 else set())
        require([(r, t) for r, t, _, _ in panel] == pairs(k, families), 'foreign problem')
        rng = Random(key(held, i, k))
        sample = key('scalar', i, k) % len(panel)
        for idx, (r, t, original, results) in enumerate(panel):
            require(len(original) == REPEATS and len(results) == len(ARMS), 'unmatched test')
            counts[f'episodes_{k}'] += REPEATS
            for j, (loss, f, first) in enumerate(original):
                tape = rng.getrandbits(64)
                require((first == 0 and loss > 0) or (4 <= first <= 512 and loss == 0),
                        'bad expert result')
                if first:
                    counts['expert_witnesses'] += 1
                    verify(k, f, r, t)
                if idx == sample and j == i % REPEATS and i % 4 == 0:
                    require(trajectory(k, r, t, tape) == [loss, f, first], 'scalar mismatch')
                    counts[f'scalar_{k}'] += 1
            for arm, (action, tail) in zip(ARMS, results, strict=True):
                m = methods[arm]
                require(action == action_for(arm, m['model'], k, r, t), 'decision drift')
                memory = m['model'][m['variant']] if arm == 'memory' else 0
                counts[f'tool_witnesses_{k}'] += check_proof(k, r, t, action, m['variant'], memory, tail)
            if results[0][0] != results[1][0]:
                counts[f'changed_actions_{k}'] += 1
    return counts, scores(test)


def audit(out, jobs):
    fit, test = (validate(out, phase) for phase in ('fit', 'test'))
    require(fit['seed'] != test['seed'], 'seed collision')
    stats = Counter()
    for k, v in load(HERE/'reach.json').items():
        for r, t, methods in v['witnesses']:
            for recipe in methods.values():
                recipe = tuple(recipe)
                confirmed(int(k), r, t, recipe, apply(int(k), r, t, recipe))
                stats['reach_certificates'] += 1
    stats['short_certificates'] = len(lemmas())
    tasks = ((a, b, fit['seed'], test['seed']) for a, b in
             zip(stream(out, 'fit'), stream(out, 'test'), strict=True))
    rows = []
    with ProcessPoolExecutor(jobs) as pool:
        for piece, row in pool.map(inspect, tasks, chunksize=8):
            stats.update(piece)
            rows.append(row)
    require(len(rows) == N and summary(rows) == load(out/'summary.json'), 'report mismatch')
    stats['runs'] = N
    stats['direct_evaluations_per_arm'] = 160*256*N
    train = stats['training_pairs']*125 + stats['tuning_pairs']*200
    six = stats['guard_episodes'] + stats['episodes_6']
    seven = stats['episodes_7']
    stats['six_evaluations_per_arm'] = train+six*512
    stats['seven_evaluations_per_arm'] = seven*512
    stats['parent_references'] = (six+seven)*512
    stats['lookup_cap_per_arm'] = 6*((train+six*25)*64+seven*25*128)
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
    print('PASS', {k: v for k, v in result.items() if not k.startswith('rule ')})
