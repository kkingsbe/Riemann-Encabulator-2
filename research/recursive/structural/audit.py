"""Reconstruct the queried candidates and independently score hits and failures."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from random import Random

from ..codes.truth import verify
from ..discovery.independent import cases
from ..ranking.proposals import BUDGET
from ..ranking.ranker import selector
from ..routing.policy import pairs, split
from ..routing.reference import reconstruct, trajectory
from ..scaling.policy import digest, key, require
from .checker import feedback
from .domain import HERE, candidates, held_pairs, materialize, statements
from .experiment import N, PANELS, REPEATS, permutation, scores, summary
from .model import ranker
from .policy import ARMS, CONTENT, IDENTITY, STRESS
from .run import load, save, stream, validate


@lru_cache(60000)
def expand(recipe):
    f, a, b, g, h = recipe
    result = 0
    for x in range(128):
        bits = format(x, '07b')
        for slot, gate in ((a, g), (b, h)):
            right = len(bits)-slot
            idx = int(bits[right-2:right], 2)
            bits = bits[:right-2]+str(gate >> idx & 1)+bits[right:]
        result |= (f >> int(bits, 2) & 1) << x
    return result


def independent(k, r, t, f):
    bits = [(f >> j) & 1 for j in range(1 << k)]
    missing = 255
    plus = minus = 0
    for a, b, c, updated in cases(k, r):
        triple = 4*bits[a]+2*bits[b]+bits[c]
        missing &= ~(1 << triple)
        delta = bits[updated]-(t >> triple & 1)
        plus += delta > 0
        minus += delta < 0
    edges = sum(1 << j for j, mask in enumerate((1, 1 << (k-1)))
                if all(x == bits[i ^ mask] for i, x in enumerate(bits)))
    cost = plus+minus+(missing.bit_count()+edges.bit_count())*(1 << (k-2))
    return cost, plus, minus, missing, edges


@lru_cache(100000)
def scalar(k, pair, recipe):
    f = expand(recipe) if len(recipe) == 5 else reconstruct(k, recipe)
    require(f == materialize(k, pair, recipe), 'reconstruction drift')
    report = independent(k, *pair, f)
    require(report == feedback(k, *pair, f), 'feedback disagreement')
    if not report[0]:
        verify(k, f, *pair)
    return report, f


def certificates():
    rows = load(HERE/'proofs.json')['witnesses']
    require(tuple((r, t) for r, t, _ in rows) == statements('double'), 'bank mismatch')
    for r, t, recipe in rows:
        require(not scalar(7, (r, t), tuple(recipe))[0][0], 'invalid certificate')
    return len(rows)


def trace(panel, pair, arm, spec, record, perm=IDENTITY):
    variant, model = spec
    k = 6 if panel == 'main' else 7
    original = candidates(panel, pair, variant)
    proposals = tuple(original[i] for i in perm)
    require(len(set(proposals)) == 25, 'bad menu')
    choose = ranker(model, k, pair, proposals) if arm in CONTENT else selector(
        'adaptive' if arm == 'positional' else arm, model, k, pair)
    log, proof = record
    require(len(log) == BUDGET and len(set(j for j, _ in log)) == BUDGET, 'repeated or missing slot')
    first, history = 0, []
    for j, value in log:
        i = choose(tuple(history))
        require(0 <= i < 25 and j == perm[i], 'out-of-policy action')
        report, f = scalar(k, pair, proposals[i])
        require(value == report[0], 'wrong verifier feedback')
        history.append((i, report if arm in CONTENT else value))
        if value == 0 and not first:
            first = f
    require(first == proof, 'wrong first proof')


def inspect(job):
    fit, test, fit_seed, test_seed = job
    i = fit['i']
    counts = Counter()
    groups = fit['groups']
    require(i == test['i'] and groups == split(key(key(fit_seed, i), 'split')), 'split drift')
    require(len(set().union(*groups.values())) == 34, 'family overlap')
    methods = fit['methods']
    require(digest(methods['structural']) == fit['restored'], 'restoration failed')
    for arm, accepted in zip(ARMS, test['deployed'], strict=True):
        m = methods[arm]
        v, model = m['spec']
        expected = methods['structural']['spec'][0] if arm == 'masked' else min(
            range(8), key=lambda j: (-m['slate'][j][0], m['slate'][j][1], j))
        require(v == expected, 'wrong variant')
        if arm not in CONTENT:
            require(model == fit['controls'][v][arm], 'wrong checkpoint')
        else:
            require(model[0] == methods['structural']['spec'][1][0], 'wrong prior')
            require(len(model[1]) == {'structural': 301, 'severity': 221}.get(arm, 0), 'wrong features')
        require(accepted == m['accepted'] == (m['guard'][0] > m['guard'][1]), 'changed gate')
    counts['retuned_menu'] = methods['structural']['spec'][0] != methods['static']['spec'][0]
    counts['changed_gate'] = methods['structural']['accepted'] != methods['static']['accepted']
    for stage in ('fit', 'tune', 'guard'):
        counts[stage+'_pairs'] = len(pairs(6, groups[stage]))
    for panel in PANELS:
        k = 6 if panel == 'main' else 7
        tasks = held_pairs(panel, groups['held'])
        block = test['panels'][panel]
        require(tasks == [(row[0], row[1]) for row in block], 'panel drift')
        rng = Random(key(test_seed, i, panel))
        sample = key('trajectory', i, panel) % len(tasks)
        for index, row in enumerate(block):
            r, t, originals, outputs, permuted = row
            require(len(originals) == REPEATS, 'wrong tape count')
            counts[panel+'_pairs'] += 1
            counts[f'expert_{k}'] += len(originals)
            for j, record in enumerate(originals):
                residual, table, first = record
                seed = rng.getrandbits(64)
                require((residual == 0 and 4 <= first <= 512) or
                        (residual > 0 and first == 0), 'expert first hit')
                if first:
                    verify(k, table, r, t)
                    counts['expert_witnesses'] += 1
                if i % 4 == 0 and index == sample and j == (i//4) % REPEATS:
                    require(trajectory(k, r, t, seed) == record, 'expert trajectory')
                    counts['trajectories'] += 1
            perm = permutation(test_seed, i, panel, (r, t))
            for arms, results, order in ((ARMS, outputs, IDENTITY), (STRESS, permuted, perm)):
                for arm, result in zip(arms, results, strict=True):
                    trace(panel, (r, t), arm, methods[arm]['spec'], result, order)
                    counts['proposals'] += BUDGET
                    counts['hits'] += sum(value == 0 for _, value in result[0])
            learned, _, masked = outputs[:3]
            require(learned == permuted[0], 'permutation drift')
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
    stats = Counter(certificates=certificates())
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
    stats['permutation_calls_per_stressed_arm'] = (stats['expert_6']+seven)*512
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
