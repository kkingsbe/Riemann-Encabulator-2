"""Third implementation. Reject any cheaper set without using a single learned cut."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import combinations
from statistics import mean
import argparse

from .study import OUT, read, write, entries, inputs, design, SIZES
from .core import G, MAX, INF, LIMIT, challenge
from .trial import lineage
from ..library import require, digest, encode


def brute(patterns, holes, rows):
    """Raw exhaustive counterexample search. No compiler, verifier or table bound."""
    triples = set(map(tuple, patterns))
    n = G*max(rows)+1
    violations = [[] for _ in range(n)]
    for z in range(n):
        for a, b in triples:
            if b <= z:
                violations[z].append(1 << (z-b) | 1 << (z-b+a))
    denied = set(holes)
    visits = 0
    for idx in range(G*G):
        a, b = divmod(idx, G)
        a, b = a+1, b+1
        if (a, a+b) in triples or a in denied or a+b in denied:
            continue
        # Only the requested claims themselves set the target widths. No
        # intermediate optimum is used to rule out a longer word.
        cut = {k: rr[idx][0] for k, rr in rows.items()}
        horizon = max(rows)
        def visit(x, k, bits):
            nonlocal visits
            visits += 1
            require(k not in cut or x >= cut[k], 'smaller raw witness')
            if k == horizon:
                return
            for z in range(x+1, min(x+G+1, upper[k+1])):
                if z in denied:
                    continue
                for pair in violations[z]:
                    if bits & pair == pair:
                        break
                else:
                    visit(z, k+1, bits | (1 << z))
        upper = {k: max(m-(h-k) for h, m in cut.items() if h >= k)
                 for k in range(3, horizon+1)}
        visit(a+b, 2, 1 | (1 << a) | (1 << (a+b)))
    return visits


def audit_one(pair):
    run, fresh = pair
    source = run['patterns']
    complete = run['arms']['full']
    books = lineage(source, complete)
    target = fresh['answers']['full']['output']
    check = Counter()

    def verify(event, ref, parent):
        doc, cost = event['output'], event['cost']
        require(event['parent'] == digest(parent) and cost['total'] == sum(cost['parts'].values())
                and cost['total'] <= LIMIT, 'parent or cost')
        require(doc['patterns'] == ref['patterns'] and doc.get('blocked') == ref.get('blocked'),
                'different hypotheses')
        truth = {r['gaps']: r['cells'] for r in ref['rules']}
        constraints = set(map(tuple, doc['patterns']))
        holes = set(doc.get('blocked', []))
        for rule, trace in zip(doc['rules'], cost['trace'], strict=True):
            k = rule['gaps']
            require(trace[:2] == [k, digest(rule)] and len(rule['cells']) == G*G, 'bad transition')
            for i, (m, w) in enumerate(rule['cells']):
                require(m == truth[k][i][0], 'different claimed answer')
                check['checked_cells'] += 1
                if w is None:
                    require(m == INF, 'missing witness')
                else:
                    require(len(w) == k+1 and w[0] == 0 and w[-1] == m and
                            all(0 < y-x <= G for x, y in zip(w, w[1:])) and
                            (w[1]-1)*G+w[2]-w[1]-1 == i and not holes.intersection(w)
                            and not any((y-x, z-x) in constraints for x,y,z in combinations(w, 3)),
                            'false witness')
                    check['checked_witnesses'] += 1
        require(cost['trace'][-1][2] == cost['total'], 'unpaid tail')
        return dict(patterns=source, rules=parent['rules']+doc['rules'])

    for mode, seq in run['arms'].items():
        chain = lineage(source, seq)
        for i, event in enumerate(seq):
            verify(event, books[-1], chain[i])
        verify(fresh['answers'][mode], target, chain[-1])
    for name, old in zip(('A', 'B'), books[1:3]):
        verify(fresh['answers'][name], target, old)
    for index, variants in enumerate(run['cuts']):
        for label, branch in variants.items():
            parent = books[index+int(label == 'restore')]
            for event in branch:
                parent = verify(event, books[-1], parent)
            if label in ('repair', 'restore'):
                begin = index+int(label == 'restore')
                require(branch == complete[begin:], 'recovery or restoration failed')
                check[label] += 1
    for doc in (books[-1], target):
        rows = {r['gaps']: r['cells'] for r in doc['rules']}
        check['raw_visits'] += brute(doc['patterns'], doc.get('blocked', []), rows)
        check['raw_claims'] += len(rows)*G*G
        check['infinite'] += sum(m == INF for row in rows.values() for m, _ in row)
    return check


def audit(out, workers):
    lock = read(out/'lock.json')
    require(lock == design(), 'unsealed sources')
    counts = {}
    seen = set()
    with ProcessPoolExecutor(workers) as pool:
        for stage, n in SIZES.items():
            folder = out/stage
            root = read(folder/'root.json')
            key = read(folder/'transfer.json')
            seal = read(folder/'seal.json')
            result = read(folder/'summary.json')
            training = list(entries(folder/'training.jsonl.gz'))
            testing = list(entries(folder/'evaluation.jsonl.gz'))
            require(seal == dict(training=sha256(b''.join(map(encode, training))).hexdigest(),
                                 root=root['key'], lock=digest(lock)) and root['lock'] == digest(lock)
                    and key['seal'] == digest(seal) and result['training'] == seal['training']
                    and result['evaluation'] == sha256(b''.join(map(encode, testing))).hexdigest()
                    and result['passed'], 'broken seal')
            for source, run, fresh in zip(inputs(root['key'], n, seen), training, testing, strict=True):
                require(source == {k:run[k] for k in source} and fresh['seed'] == source['seed'],
                        'different draw')
                doc = fresh['answers']['full']['output']
                require(challenge(source['patterns'], digest([key['key'], run['seed']]))
                        == (doc['patterns'], doc['blocked']), 'different transfer')
            stats = sum(pool.map(audit_one, zip(training, testing, strict=True)), Counter())
            for j, name in enumerate(('B','C')):
                options = Counter()
                for trial in training:
                    routes = trial['cuts'][j]
                    costs = {label: sum(e['cost']['total'] for e in routes[label][:take])
                             for label, take in [('skip', 1), ('repair', 2), ('last', 2)]}
                    options[min(costs, key=costs.get)] += 1
                stats[name+'_routes'] = dict(options)
            counts[stage] = dict(stats)
            print(stage, counts[stage], flush=True)
    return counts


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    report = audit(OUT, args.workers)
    p = OUT/'audit.json'
    if p.exists():
        require(read(p) == report, 'changed audit')
    else:
        write(p, report)
