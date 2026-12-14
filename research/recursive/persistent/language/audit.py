"""Check the sealed stream, mathematical witnesses and selector decisions."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
from pathlib import Path

from ...codes.truth import REPS, verify
from ...discovery.independent import draws, solve
from ..library import digest, require
from .checker import inline, check_occurrences
from .environment import ARMS, CAP, OUT, ROUNDS, assessment, families, training
from .study import N, design, entries, read, write
from .vm import apply, scalar


def seal(path):
    h = sha256()
    with gzip.open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def witnesses(result, tasks):
    seen = set()
    for i, f in result['hits']:
        require(type(i) is int and 0 <= i < len(tasks) and i not in seen, 'invalid hit')
        seen.add(i)
        verify(4, f, *tasks[i][:2])
    return {tuple(tasks[i][:2]) for i in seen}


def decision(slate, tokens, lib):
    mask = apply(inline(tokens, lib), slate['masks'], slate['count'], slate['generation']-1,
                 slate['generation']-1, ROUNDS, draws(slate['seed']))
    indices = range(slate['count'])
    return [i for bit in (1, 0) for i in indices if (mask >> i) & 1 == bit][:2]


def rank(controller, history, lib):
    chosen = [s['scores'][i] for s in history for i in decision(s, controller, lib)]
    return [sum(v[0] for v in chosen), -sum(v[1] for v in chosen)]


def audit_arm(stats, root, arm, trial, part, observed, tests):
    lib, past, controller = {}, [], [2]
    practice, unseen = map(set, families(root))
    require(not practice & unseen and {REPS[r[0]] for r in tests} == unseen, 'data leakage')
    require(len(part['events']) == ROUNDS and len(part['snapshots']) == len(observed) == ROUNDS+1,
            'missing generation')
    total = 0
    for g, (doc, outcome) in enumerate(zip(part['snapshots'], observed)):
        if g:
            rows = training(root, g)
            e = part['events'][g-1]
            require({REPS[r[0]] for r in rows} <= practice and e['tasks'] == digest(rows),
                    'training leakage')
            require(e['generation'] == g and e['work'] == sum(e['charges'].values()) <= CAP,
                    'training work')
            total += e['work']
            programs, results = e['programs'], e['results']
            require(len(programs) == len(results) == 20 and
                    all(len(p) == 8 if arm == 'A' else 1 <= len(p) <= 16 for p in programs),
                    'unequal opportunity')
            for result in results:
                witnesses(result, rows)
                stats['practice_hits'] += len(result['hits'])
            require(e['before'] == controller, 'selector jumped')
            proposals, slate = e['proposals'], e['slate']
            require((arm in 'CD' or not proposals) and bool(slate) == bool(proposals), 'arm')
            for b in proposals:
                check_occurrences(b, programs[:12], results[:12], lib)
            if slate:
                require(slate['scores'] == [[len(r['hits']), r['loss']]
                        for r in results[12:12+len(proposals)]], 'probe scores')
                past.append(slate)
                picks = decision(slate, controller, lib)
                fixed = list(range(min(len(proposals), 2)))
                require(picks == e['picks'] and fixed == e['frozen'], 'selector mismatch')
                if arm == 'D':
                    actual = sum(slate['scores'][i][0] for i in picks)
                    baseline = sum(slate['scores'][i][0] for i in fixed)
                    stats['D_current_picks'] += actual
                    stats['D_fixed_on_same_slates'] += baseline
                    stats['D_oracle'] += sum(sorted((s[0] for s in slate['scores']), reverse=True)[:2])
                    if set(picks) != set(fixed):
                        stats['D_changed_better' if actual > baseline else
                              'D_changed_worse' if actual < baseline else 'D_changed_tie'] += 1
                expected = sorted(i for i in picks if slate['scores'][i][0])
                require([a['index'] for a in e['admissions']] == expected, 'admission drift')
            else:
                require(not e['admissions'] and not e['picks'], 'empty slate')
            for record in e['admissions']:
                key = record['key']
                body = proposals[record['index']]['body']
                require(key == digest(body) and not record['withdrawn'] and key not in lib,
                        'bad identity')
                for shift in range(4):
                    expanded = inline(body['tokens'], lib, shift)
                    ref = [(b if b % 8 < 2 else b//32*32+(b//8+shift) % 4*8+b % 8)
                           for b in body['expansion']]
                    require(expanded == ref, 'changed instruction')
                    stats['expansions'] += 1
                lib[key] = body
            if slate:
                require(rank(controller, past, lib) == e['old'] and
                        rank(e['challenger'], past, lib) == e['new'], 'edited rewards')
                if arm == 'D' and e['new'] > e['old']:
                    stats['D_in_sample_gain'] += e['new'][0]-e['old'][0]
                    controller = e['challenger']
                    require(any(type(t) is list for t in controller), 'no learned call')
            require(controller == e['after'] and e['vocabulary'] == digest(doc['library']),
                    'unearned selector')
        require(doc['selector'] == controller and doc['library']['definitions'] ==
                [[k, v] for k, v in lib.items()], 'package drift')
        code = inline(doc['solver'], lib)
        deployed = outcome['result']
        require(code == deployed['code'] and (not g or code == e['pool'][0]), 'wrong champion')
        success = deployed['result']
        require(outcome['solved'] == len(witnesses(success, tests)), 'coverage error')
        stats['assessment_hits'] += len(success['hits'])
        expected_bill = (64*96+16*92)*len(tests)+64*len(success['hits'])+deployed['load']
        require(outcome['total'] == expected_bill+total, 'assessment costs')
        if g == 1+trial % ROUNDS:
            j = trial % len(tests)
            if arm == 'A':
                err, genome, _ = solve(int.from_bytes(bytes(code), 'little'), [4]+tests[j])
                witness = genome*2
            else:
                err, witness = scalar(code, tests[j])
            require(dict(success['hits']).get(j) == (None if err else witness), 'scalar drift')
            stats['scalar_checks'] += 1


def audit(out):
    lock, draw, held, scores = [read(out/(k+'.json')) for k in ('lock', 'seed', 'held', 'summary')]
    require(draw['lock'] == digest(lock) and all(lock[k] == v for k, v in design().items()),
            'lock mismatch')
    require(held['fit'] == seal(out/'fit.jsonl.gz') and scores['held'] == digest(held)
            and scores['test'] == seal(out/'test.jsonl.gz'), 'bad seals')
    stats = Counter()
    pairs = zip(entries(out/'fit.jsonl.gz'), entries(out/'test.jsonl.gz'), strict=True)
    for i, (fit, test) in enumerate(pairs):
        root = digest([draw, i])
        tasks = assessment(root, held['seed'])
        require(root == fit['root'] == test['root'] and test['tasks'] == tasks, 'pair changed')
        for arm in ARMS:
            audit_arm(stats, root, arm, i, fit['arms'][arm], test['arms'][arm], tasks)
        stats['pairs'] += 1
    require(stats['pairs'] == N, 'missing trial')
    return dict(stats)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--save', action='store_true')
    args = parser.parse_args()
    result = audit(args.out)
    if args.save:
        write(args.out/'audit.json', result)
    else:
        require(result == read(args.out/'audit.json'), 'audit drift')
    print(result)
