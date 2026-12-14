"""Fresh targets. Only the frozen result crosses the source boundary."""
from random import Random
from statistics import mean
from time import process_time_ns

from .policy import MODES, compile_moves
from .tasks import assumptions, draw, shape
from .solve import solve, Meter
from .verify import witness, prove, side_conditions
from ..library import digest, require

SIZES = {'route': 12, 'tree': 11}
STAGES = {'pilot': 6, 'development': 10, 'assessment': 32}
FIXED = ('adjacent', 'local4', 'local6', 'direct8')


def cases(key, family, count, used):
    records = []
    index = 0
    while len(records) < count:
        seed = digest([key, family, index])
        index += 1
        q = draw(family, seed, SIZES[family])
        sign = shape(q)
        if sign in used:
            continue
        used.add(sign)
        records.append(dict(seed=seed, shape=sign, question=q))
    return records


def proof(q, frozen, scores):
    mask = [[t, k, x] for (t, k), x in assumptions(q).items()]
    missing = side_conditions(q, mask)
    moves, matrices = compile_moves(q, frozen, 'transfer', Meter())
    claim = scores['transfer']
    fingerprint = digest([[t, k, row] for (t, k), row in matrices.items()])
    require(fingerprint == claim['proof'] == scores['direct8']['proof'] and
            digest(moves) == claim['moves'] == scores['direct8']['moves'] and
            claim['nodes'] == scores['direct8']['nodes'], 'target relaxation disagrees')
    backoff = 0
    for (_, k), cells in matrices.items():
        if k > 2:
            for cell, rule in zip(cells, frozen['bank'][k-3], strict=True):
                require(cell <= rule['cap'], 'not a weakening')
                backoff += int(cell < rule['cap'])
    require(backoff > 0, 'no actual relaxation')
    for record in scores.values():
        require(record['result'][0] == claim['result'][0], 'different answer')
        witness(q, record['result'])
    return dict(masks=mask, missing=missing, weakened=backoff, visits=prove(q, claim['result']))


def evaluate(args):
    case, book = args
    q = case['question']
    scores = {}
    times = {}
    arms = list(MODES)
    Random(case['seed']).shuffle(arms)
    for mode in arms:
        start = process_time_ns()
        scores[mode] = solve(q, book if mode == 'transfer' else None, mode)
        times[mode] = process_time_ns()-start
    start = process_time_ns()
    evidence = proof(q, book, scores)
    # Deliberately unsound negative control. Never present it as a certified result.
    stale = solve(q, book, 'transfer', unsafe=True)
    witness(q, stale['result'])
    times['audit_and_negative'] = process_time_ns()-start
    return dict(**case, scores=scores, evidence=evidence, unsafe=stale), times


def paired(gains):
    rng = Random(9717)
    n = len(gains)
    boot = sorted(sum(rng.choices(gains, k=n))/n for _ in range(10000))
    return dict(mean=mean(gains), interval=[boot[125], boot[9874]], wins=sum(x > 0 for x in gains),
                ties=gains.count(0), worst=min(gains), best=max(gains))


def summary(rows):
    n = len(rows)
    compare = {}
    for arm in (*FIXED, 'best'):
        pairs = [(x['scores']['transfer']['total'],
                  min(x['scores'][m]['total'] for m in FIXED) if arm == 'best'
                  else x['scores'][arm]['total']) for x in rows]
        compare[arm] = paired([1-v/u for v, u in pairs])
        compare[arm]['batch'] = 1-sum(v for v, _ in pairs)/sum(u for _, u in pairs)
    costs = {m: {k: mean(x['scores'][m][k] for x in rows) for k in ('total', 'nodes')}
             for m in MODES}
    bad = sum(row['unsafe']['result'][0] != row['scores']['transfer']['result'][0] for row in rows)
    passes = dict(effect=compare['best']['mean'] >= .05,
                  confidence=compare['best']['interval'][0] > 0,
                  opportunity=compare['adjacent']['mean'] >= .10,
                  harmful_reuse=bad > 0)
    return dict(n=n, checks=passes, passed=all(passes.values()), costs=costs, savings=compare,
                wrong_if_blind=bad, weakened=sum(x['evidence']['weakened'] for x in rows),
                absent=sum(x['evidence']['missing'] for x in rows),
                feasible=sum(x['scores']['transfer']['result'][0] < 127 for x in rows))
