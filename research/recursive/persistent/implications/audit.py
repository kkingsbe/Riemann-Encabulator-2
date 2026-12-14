"""Independent split, proof and ledger audit of every archived decision."""
from hashlib import sha256
from statistics import mean

from .study import OUT, STAGES, SIZES, read, write, entries, sealed, design, cases
from .verify import prove, witness, side_conditions
from .learn import specialize
from .policy import rebuild, compile_moves
from .solve import Meter
from ..library import digest, encode, require


def raw_shapes(q):
    """Canonicalize an unweighted graph or an unrooted marked tree independently."""
    n = q['length']
    if q['family'] == 'route':
        arcs = {(u, v) for u, v, toll in q['arcs']}
        degrees = sorted((sum(v == j for _, v in arcs), sum(u == j for u, _ in arcs))
                         for j in range(n+1))
        for orientation in (arcs, {(v, u) for u, v in arcs}):
            reachable = {0}
            for _ in range(n):
                reachable |= {v for u, v in orientation if u in reachable}
            require(len(reachable) == n+1, 'not strongly connected')
        return digest(degrees)

    graph = [[] for _ in range(n+len(q['leaves'])+1)]
    for j in range(1, len(graph)):
        u = j-1 if j <= n else q['leaves'][j-n-1]
        graph[u].append(j)
        graph[j].append(u)
    require(max(map(len, graph)) > 2, 'unbranched tree')

    def root(x, back):
        return (x in q['landmarks'], sorted(root(v, x) for v in graph[x] if v != back))
    return digest(min(root(u, None) for u in range(len(graph))))


def audit(folder):
    require(design() == read(folder/'lock.json'), 'source lock')
    book = sealed(folder)
    used, shapes, stats = set(), set(), {}
    for stage, n in STAGES.items():
        path = folder/stage
        keys = read(path/'keys.json')
        require(keys['seal'] == digest(read(folder/'seal.json')), 'wrong parent')
        summary = read(path/'summary.json')
        stats[stage] = {}
        for f in SIZES:
            h = sha256()
            visits = missing = weak = count = attempts = wrong = 0
            saved = []
            for draw, row in zip(cases(keys['keys'][f], f, n, used),
                                 entries(path/(f+'.jsonl.gz')), strict=True):
                h.update(encode(row))
                require(all(row[k] == draw[k] for k in draw), 'changed draw')
                q = row['question']
                shape = raw_shapes(q)
                require(shape not in shapes, 'structural contamination')
                shapes.add(shape)
                missing += side_conditions(q, row['evidence']['masks'])
                expected = row['scores']['transfer']['result']
                nodes = prove(q, expected)
                require(nodes == row['evidence']['visits'], 'changed exhaustive search')
                visits += nodes
                comparison = []
                for mode, bill in row['scores'].items():
                    require(sum(bill['parts'].values()) == bill['total'] <= 100_000_000, 'bill')
                    require(bill['result'][0] == expected[0], 'optimum changed')
                    witness(q, bill['result'])
                    attempts += 1
                    if mode != 'transfer':
                        comparison.append(bill['total'])
                saved.append(1-row['scores']['transfer']['total']/min(comparison))
                wrong += int(row['unsafe']['result'][0] != expected[0])
                # Rebuild every condition from the target and compare its
                # resulting numbers to the entire transferred relaxation.
                policy, tables = compile_moves(q, None, 'direct8', Meter())
                require(digest(policy) == row['scores']['transfer']['moves'], 'wrong proposals')
                for t, k, mask in row['evidence']['masks']:
                    if k > 2:
                        cell = specialize(book, k, mask, Meter())
                        require(cell == tables[t, k], 'guard disagrees with direct minimization')
                        count += len(cell)
                        weak += sum(a < b['cap'] for a, b in zip(cell, book['bank'][k-3], strict=True))
            doc = summary[f]
            require(h.hexdigest() == doc['stream'] and wrong == doc['wrong_if_blind']
                    and missing == doc['absent'] and weak == doc['weakened']
                    and mean(saved) == doc['savings']['best']['mean'] and doc['passed'], 'score')
            stats[stage][f] = dict(shapes=n, checked_answers=attempts, visits=visits,
                                   verified_bounds=count, weakened=weak, blind_errors=wrong)
    # Check all 1,024 possible sets of four-edge hypotheses, including
    # unobserved ones that neither of the two target families can realize.
    for mask in range(1 << 10):
        require(specialize(book, 4, mask, Meter()) == rebuild(4, mask, Meter()),
                'arbitrary hypothesis mismatch')
    return dict(stages=stats, distinct_shapes=len(shapes), additional_bounds=1024*36)


if __name__ == '__main__':
    report = audit(OUT)
    path = OUT/'audit.json'
    if path.exists():
        require(read(path) == report, 'audit changed')
    else:
        write(path, report)
    print(report)
