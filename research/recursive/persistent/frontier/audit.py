"""Independent assessment and counterfactual replay.

The batched refutation has access to future questions. It is deliberately
outside every online solver, and uses neither their DP nor their witnesses
to construct any routes.
"""
from collections import Counter
from itertools import accumulate

from .study import OUT, STAGES, ORDERS, design, draws, entries, store, read
from .problem import ordering, QUESTIONS, INF
from .solver import Solver
from .verifier import Judge
from .trial import ARMS
from ..library import digest, require


def square(labels):
    return any(sum(labels[-d:]) == sum(labels[-2*d:-d]) for d in range(1, len(labels)//2+1))


def exhaustive(q, statuses, costs):
    n = q['length']
    edges = [[] for _ in range(n+1)]
    for i, (u, v, d) in enumerate(q['arcs']):
        active = sum(1 << j for j, closed in enumerate(statuses) if not closed >> i & 1)
        if v:
            edges[u].append((v, d, active))
    might_win = [sum(1 << j for j, value in enumerate(costs) if value > x)
                 for x in range(n*6+1)]
    visits = 0

    def visit(u, left, labels, cost, valid):
        nonlocal visits
        visits += 1
        require(left, 'an independently found route beats the claim')
        r = len(left)-1
        for v, d, active in edges[u]:
            if v not in left:
                continue
            # The only lower bound used is one per remaining edge.
            subset = valid & active & might_win[cost+d+r]
            if subset and not square(labels+(d,)):
                visit(v, left-{v}, labels+(d,), cost+d, subset)
    visit(0, set(range(1, n+1)), (), 0, (1 << len(costs))-1)
    return visits


def check_path(q, weights, path):
    n = q['length']
    require(1 <= len(path) <= n+1 and path[0] == 0 and len(set(path)) == len(path), 'bad prefix')
    bits, labels = 0, []
    for u, v in zip(path, path[1:]):
        cost, flag = weights[u, v]
        bits |= flag
        labels.append(cost)
        require(not square(labels), 'forbidden block')
    return bits, labels


def proof_cover(q, learner):
    """Prove that the saved frontier covers all potentially valid completions."""
    n = q['length']
    certificate = Judge(q)
    weights = certificate.weight
    tips = {}
    for lower, level in enumerate(learner.live):
        for u, mask, last, seq, path, needs in level:
            used, tolls = check_path(q, weights, path)
            actual = sum(1 << v for v in set(range(1, n+1))-set(path))
            require(u == path[-1] and mask == actual and last == (tolls[-1] if tolls else 0)
                    and used == needs and list(accumulate([0]+tolls)) == list(seq), 'bad state')
            if mask:
                first, second = certificate.bounds[u, mask >> 1]
                extra = (first if first[1] != last else second)[0]
            else:
                extra = 0
            require(lower <= sum(tolls)+extra and path not in tips, 'unsafe or duplicate bound')
            tips[path] = lower
    pending = len(tips)
    for cost, path, required in learner.found:
        used, tolls = check_path(q, weights, path)
        require(len(path) == n+1 and path not in tips and used == required and
                cost == sum(tolls), 'bad completed entry')
        tips[path] = cost

    def cover(path, left, tolls):
        if path in tips:
            tips.pop(path)
            return
        require(left, 'uncovered valid path')
        for v, d, _ in certificate.rows[path[-1]]:
            if not left & (1 << v):
                continue
            child = left ^ (1 << v)
            if child:
                first, second = certificate.bounds[v, child >> 1]
                if (first if first[1] != d else second)[0] == INF:
                    continue
            if not square(tolls+[d]):
                cover(path+bytes([v]), child, tolls+[d])
    cover(bytes([0]), (2 << n)-2, [])
    require(not tips, 'overlapping or unreachable proof terms')
    return [pending, len(learner.found)]


def intervene(q, masks, original):
    cut = len(masks)//2
    main = Solver(q, 'scan')
    for j, mask in enumerate(masks[:cut]):
        require(main.answer(mask)[0] == original['answers'][j][0], 'different prefix')
    size = proof_cover(q, main)
    # Withdraw only the conditional index. Keep all the solved paths and the
    # entire suffix DP. Rediscovery proceeds normally. Bill the smaller snapshot.
    withdrawn = Solver(q, 'scan')
    withdrawn.found = main.found.copy()
    withdrawn.bill = main.bill.copy()
    judge = Judge(q)
    main.checkpoint()
    withdrawn.checkpoint()
    require(main.checkpoints == original['checkpoint'], 'failed restore')
    for j, mask in enumerate(masks[cut:], cut):
        restored = main.answer(mask)
        replayed = [restored[0], list(restored[1]) if restored[1] else None]
        require(replayed == original['answers'][j], 'restoration changed witness')
        verdict = withdrawn.answer(mask)
        require(verdict[0] == restored[0], 'withdrawal changed cost optimum')
        judge.check(mask, verdict)
    solver_bill = sum(v for k, v in original['ledger'].items()
                      if k not in ('proof', 'proof_setup', 'answer', 'export'))
    require(solver_bill == sum(main.bill.values()), 'restoration changed ledger')
    extra = sum(withdrawn.bill.values())-solver_bill
    return dict(terms=size, delta=extra, restored=original['cost'],
                withdrawn=original['cost']+extra,
                fresh_expansions=withdrawn.count['expanded'])


def audit(out):
    require(read(out/'lock.json') == design(), 'drift')
    seen, records, counts = set(), [], Counter()
    for stage in STAGES:
        path = out/stage
        root = read(path/'key.json')
        networks = read(path/'networks.json')
        require(draws(root['key'], stage, seen) == networks, 'bad inputs')
        if stage not in ('assessment', 'uniform'):
            continue
        group = list(entries(path/'receipts.jsonl.gz'))
        for case in networks:
            orders = [s for s in group if s['root'] == case['root']]
            require(sorted(r['order'] for r in orders) == sorted(ORDERS), 'missing order')
            q = case['graph']
            weights = {(u, v):(d, 1 << j) for j, (u, v, d) in enumerate(q['arcs'])}
            status = case['variants']
            require(len(set(status)) == QUESTIONS, 'repeated question')
            truth = {}
            paths = {}
            for r in orders:
                require(set(r['results']) == set(ARMS) and
                        ordering(status, r['order']) == r['variants'], 'unmatched arms')
                for method, trial in r['results'].items():
                    require(trial['cost'] == sum(trial['ledger'].values()) == trial['curve'][-1]
                            and all(a < b for a, b in zip(trial['curve'], trial['curve'][1:]))
                            and digest(trial['answers']) == trial['delivery'], 'cost ledger mismatch')
                    for mask, (cost, path) in zip(r['variants'], trial['answers'], strict=True):
                        require(truth.setdefault(mask, cost) == cost, 'price mismatch')
                        if cost == INF:
                            require(path is None, 'unexpected witness')
                        else:
                            key = tuple(path)
                            if key not in paths:
                                paths[key] = check_path(q, weights, key)
                            used, tolls = paths[key]
                            require(not mask & used and len(tolls) == q['length'] and
                                    sum(tolls) == cost, 'false winner')
                        counts[stage+'_answers'] += 1
                if stage == 'assessment':
                    records.append(dict(root=case['root'], order=r['order'],
                                        **intervene(q, r['variants'], r['results']['learn'])))
            counts[stage+'_refutation_nodes'] += exhaustive(q, status, [truth[x] for x in status])
            counts[stage+'_queries'] += len(status)
            counts[stage+'_impossible'] += sum(v == INF for v in truth.values())
    results = {}
    for order in ORDERS:
        trials = [r for r in records if r['order'] == order]
        results[order] = dict(wins=sum(r['delta'] > 0 for r in trials),
                              saving=1-sum(r['restored'] for r in trials)/sum(r['withdrawn'] for r in trials),
                              terms=sum(sum(r['terms']) for r in trials))
    return dict(records=records, counts=dict(counts), intervention=results)


if __name__ == '__main__':
    result = audit(OUT)
    path = OUT/'audit.json'
    store(path, result, path.exists())
    print(result['counts'], result['intervention'])
