"""Review the sealed proofs without invoking the proposer or the coefficient solver."""
import argparse
from collections import Counter
from math import prod
from pathlib import Path
from random import Random

from ..language.audit import seal
from ..language.study import entries, read, write
from ..library import digest, encode, require
from .checker import verify_chain, verify_solution
from .core import Meter
from .engine import ARMS, Library
from .study import OUT, BUDGET, COUNTS, TASKS, design, labels


def value(poly, x):
    return sum(c*prod(x[i] for i in m) for m, c in poly)


def tangent(poly, x, v):
    result = 0
    for m, coefficient in poly:
        a, b = coefficient, 0
        for i in m:
            a, b = a*x[i], a*v[i]+b*x[i]
        result += b
    return result


def point_test(source, solution, root):
    rng = Random(root)
    for _ in range(2):
        x = [rng.randint(-7, 7) for _ in range(source['arity'])]
        for kind, images in source['actions']:
            y = [value(p, x) for p in images]
            if kind == 'map':
                require(value(solution, x) == value(solution, y), 'integer counterexample')
            else:
                require(tangent(solution, x, y) == 0, 'derivative counterexample')


def inspect_solution(question, result, reference, root, mode, stats, checked):
    doc = result['solution']
    head = digest(question)
    archive = doc['archive']
    require(archive['root'] == question, 'not the requested problem')
    links = []
    for link in archive['links']:
        require(link['parent'] == head, 'dangling action')
        links.append(dict(features=link['features'], reduced=link['reduced']))
        head = digest(link)
    require(archive['head'] == head, 'unbound publication')
    integrals = doc['integrals']
    require(len(integrals) == len(links)+1, 'missing identity')
    if mode == 'full':
        require(len(links) == len(reference['links'])+1 and len(links) >= 2,
                'invariant did not use the archived library')
        for orig, fresh in zip(reference['links'], links):
            require(orig['features'] == fresh['features'], 'new coordinates substituted')
            require(orig['reduced'] != fresh['reduced'], 'action was already available')
            stats['induced_systems'] += 1
            stats['operator_laws'] += sum(len(images) for _, images in fresh['reduced']['actions'])
        require(links[-1]['reduced']['arity'] == 1, 'not reusable')
        require(integrals[-1] == [[[0], 1]], 'not in final coordinate')
        stats['full_proofs'] += 1
        stats['max_depth'] = max(stats['max_depth'], len(links))
    meter = Meter(10**8)
    if links:
        verify_chain(question, links, integrals, meter)
    # Check each distinct raw witness independently, including the direct controls.
    target = digest([question, integrals[0]])
    if target not in checked:
        verify_solution(question, integrals[0], meter)
        point_test(question, integrals[0], root)
        checked.add(target)
        stats['distinct_witnesses'] += 1
    stats['all_proofs'] += 1


def audit(out):
    require(read(out/'lock.json') == design(), 'design changed')
    parent = digest(design())
    roots, seen, checked = set(), set(), set()
    stats = Counter()
    for stage in COUNTS:
        folder = out/stage
        initial = read(folder/'seed.json')
        challenge = read(folder/'challenge.json')
        report = read(folder/'summary.json')
        require(initial['parent'] == parent and report['initial'] == digest(initial)
                and challenge['parent'] == seal(folder/'libraries.jsonl.gz')
                and report['challenge'] == digest(challenge)
                and report['proofs'] == seal(folder/'proofs.jsonl.gz'), 'broken stage sequence')
        masks = {k: Counter() for k in TASKS}
        sequence = zip(labels(stage, initial), entries(folder/'libraries.jsonl.gz'),
                       entries(folder/'proofs.jsonl.gz'), strict=True)
        for label, record, case in sequence:
            k, n, root = label['kind'], label['size'], label['root']
            require(root not in roots and all(record[i] == v for i, v in label.items())
                    and case['root'] == root and k == case['kind'], 'case drift or repeated seed')
            roots.add(root)
            calibration = TASKS[k](root, n)
            question = TASKS[k](root, n, digest([challenge, root]))
            require(question == case['question'] and digest(question) not in seen and
                    calibration == record['learned']['root'] and calibration != question,
                    'not fresh')
            seen.add(digest(question))
            Library.load(record['learned'], Meter(BUDGET))
            proved = set()
            results = case['results']
            require(set(results) == (set(ARMS) if k == 'tandem' else set(ARMS)-{'recover'}),
                    'missing control')
            for a, r in results.items():
                require(r['work'] == sum(r['charges'].values()) <= BUDGET, 'work mismatch')
                require(r['status'] in ('budget', 'proved', 'no_kernel_in_view'), 'rejected evidence')
                if a in ('full', 'flat'):
                    require(r['learning'] == record['work'] and
                            r['archive_hash'] == digest(record['learned']), 'calibration drift')
                if r['status'] == 'budget':
                    require(r['work'] == BUDGET and 'solution' not in r, 'invalid cutoff')
                if r['status'] == 'proved':
                    require(r['charges']['publish'] == len(encode(r['solution'])), 'unbilled proof')
                    inspect_solution(question, r, record['learned'], root, a, stats, checked)
                    proved.add(a)
                stats['runs'] += 1
            m = masks[k]
            m['runs'] += 1
            m['checked'] += int('full' in proved)
            m['direct'] += bool(proved & {'raw', 'ordered', 'peel'})
            m['nested'] += int('full' in proved and len(record['learned']['links']) >= 2)
            m['reduced_controls'] += bool(proved & {'one', 'cold', 'recover', 'flat'})
        gates = []
        for k, m in masks.items():
            n, count = m['runs'], m['checked']
            valid = count/n >= .75 and (count-m['direct'])/n >= .2
            if k == 'tandem':
                valid &= m['nested']/n >= .75 and (count-m['reduced_controls'])/n >= .2
            gates.append(valid)
            require(n == COUNTS[stage] and all(report['workloads'][k][f] == v for f, v in m.items())
                    and valid == report['workloads'][k]['passed'], 'decision mismatch')
        require(report['passed'] == all(gates), 'wrong gate')
        parent = digest(report)
        if not report['passed']:
            break
    require(read(out/'decision.json') == dict(stage=stage, summary=parent,
                                              numerical_gates=report['passed']), 'final decision')
    return dict(stats, unique_questions=len(seen))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=OUT)
    p.add_argument('--save', action='store_true')
    a = p.parse_args()
    result = audit(a.out)
    if a.save:
        write(a.out/'audit.json', result)
    else:
        require(read(a.out/'audit.json') == result, 'audit drift')
    print(result)
