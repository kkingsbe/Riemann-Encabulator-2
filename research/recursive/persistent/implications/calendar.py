"""Supplementary scheduled-route adapter. The implication program is immutable."""
from hashlib import sha256
from itertools import accumulate, combinations
from random import Random
from secrets import token_hex

from .study import HERE, OUT, STAGES, entries, read, store, sealed
from .experiment import cases, paired
from .learn import specialize
from .policy import MODES, rebuild
from .solve import Meter
from ..library import digest, require


def inputs(key):
    used = {row['shape'] for stage in STAGES
            for row in entries(OUT/stage/'route.jsonl.gz')}
    seen = set()
    for item in cases(key, 'route', 32, used):
        rng = Random(item['seed'])
        while True:
            spans = tuple(rng.randint(1, 2) for _ in range(12))
            canonical = min(spans, spans[::-1])
            if canonical not in seen:
                seen.add(canonical)
                break
        yield dict(**item, durations=list(spans))


def tables(times, mode, book, cache, bill):
    out = []
    size = {'adjacent': 2, 'local4': 4, 'local6': 6}.get(mode, 8)
    n = len(times)-1
    for start in range(n-1):
        for k in range(2, min(size, n-start)+1):
            triples = list(combinations(range(start, start+k+1), 3))
            mask = sum(1 << b for b, (i, j, h) in enumerate(triples)
                       if times[i]+times[h] == 2*times[j])
            bill.pay('scope', len(triples)+1)
            if (k, mask) not in cache:
                if mode == 'transfer' and k > 2:
                    cache[k, mask] = specialize(book, k, mask, bill)
                else:
                    cache[k, mask] = rebuild(k, mask, bill)
            out.append((start, k, mask, cache[k, mask]))
    return out


def optimize(q, times, data, bill):
    n = q['length']
    matrices = {(t, k): row for t, k, _, row in data}
    floor = [0]*(n+1)
    bounds = {}
    for t in reversed(range(n)):
        low = []
        start = max(0, t-1)
        for last in (range(1, 7) if t else [0]):
            costs = []
            for d in range(1, 7):
                cost = d+(min(bounds[t+1, d]) if t+1 < n else 0)
                bill.pay('compile', 8)
                for k in range(2, 9):
                    if (start, k) not in matrices:
                        break
                    row = matrices[start, k]
                    idx = 6*(last-1)+d-1
                    price = row[idx] if last else min(row[(d-1)*6:d*6])
                    cost = max(cost, price-last+floor[start+k])
                    bill.pay('compile', 3)
                costs.append(cost)
            bounds[t, last] = costs
            low.append(min(costs))
        floor[t] = min(low)
    adjacency = [[] for _ in range(n+1)]
    incoming = [127]*(n+1)
    for a, b, d in q['arcs']:
        adjacency[a].append((d, b))
        incoming[b] = min(incoming[b], d)
    for arcs in adjacency:
        arcs.sort()
    bill.pay('graph', len(q['arcs'])*5)
    ends = [[] for _ in times]
    for i, j, h in combinations(range(n+1), 3):
        if times[h]-times[j] == times[j]-times[i]:
            ends[h].append((i, j))
    best, witness = 127, None

    def visit(path, paid, remaining, last):
        nonlocal best, witness
        bill.pay('node', 5)
        pos = len(path)
        for d, v in adjacency[path[-1]]:
            bill.pay('choice', 4)
            total = paid[-1]+d
            if total+n-pos >= best:
                break
            if v in path:
                continue
            left = remaining-incoming[v]
            bill.pay('guard', 4)
            if total+left >= best or paid[-1]+bounds[pos-1, last][d-1] >= best:
                continue
            for i, j in ends[pos]:
                bill.pay('relation', 3)
                if paid[i]+total == 2*paid[j]:
                    break
            else:
                if pos == n:
                    best, witness = total, list(path+(v,))
                    bill.pay('incumbent', n+1)
                    break
                visit(path+(v,), paid+(total,), left, d)

    visit((0,), (0,), sum(incoming[1:]), 0)
    return [best, witness]


def check(item, result):
    q, durations = item['question'], item['durations']
    price, path = result
    weights = {(a, b): d for a, b, d in q['arcs']}
    n = q['length']

    groups = {h: [(i, j) for j in range(1, h) for i in range(j)
                  if sum(durations[i:j]) == sum(durations[j:h])] for h in range(1, n+1)}

    def valid(costs):
        return all(sum(costs[i:j]) != sum(costs[j:]) for i, j in groups[len(costs)])

    if path is not None:
        require(path[0] == 0 and sorted(path) == list(range(n+1)), 'invalid path')
        tolls = [weights[i, j] for i, j in zip(path, path[1:])]
        require(sum(tolls) == price and all(valid(tolls[:j]) for j in range(1, n+1)), 'bad toll')
    else:
        require(price == 127, 'missing route')

    def cheaper(last, unseen, costs, spent):
        require(unseen, 'better route exists')
        for v in unseen:
            toll = weights.get((last, v), 127)
            if spent+toll+len(unseen)-1 >= price:
                continue
            if valid(costs+(toll,)):
                cheaper(v, unseen-{v}, costs+(toll,), spent+toll)
    cheaper(0, set(range(1, n+1)), (), 0)


def run(key, frozen):
    records = []
    caches = {m: {} for m in MODES}
    for item in inputs(key):
        times = list(accumulate([0]+item['durations']))
        costs, answers, signatures = {}, {}, {}
        for mode in MODES:
            meter = Meter(100_000_000)
            data = tables(times, mode, frozen, caches[mode], meter)
            signatures[mode] = digest(data)
            answers[mode] = optimize(item['question'], times, data, meter)
            costs[mode] = meter.total
        require(signatures['direct8'] == signatures['transfer'], 'different prices')
        require(all(result == answers['transfer'] for result in answers.values()), 'different solutions')
        check(item, answers['transfer'])
        records.append(dict(**item, scores=costs, relaxation=signatures['transfer'],
                            result=answers['transfer']))
    scores = [r['scores'] for r in records]
    best = paired([1-x['transfer']/min(x[m] for m in MODES if m != 'transfer') for x in scores])
    direct = paired([1-x['transfer']/x['direct8'] for x in scores])
    return dict(records=records, profiles=len(caches['transfer']), best=best, direct=direct)


if __name__ == '__main__':
    path = OUT/'calendar-lock.json'
    replay = path.exists()
    lock = {f:sha256((HERE/f).read_bytes()).hexdigest() for f in ('calendar.py', 'CALENDAR.md')}
    store(path, dict(book=read(OUT/'seal.json')['book'], sources=lock), replay)
    keyfile = OUT/'calendar-key.json'
    key = read(keyfile)['key'] if replay else token_hex(32)
    store(keyfile, dict(key=key, lock=digest(read(path))), replay)
    report = run(key, sealed(OUT))
    store(OUT/'calendar.json', report, replay)
    print({k:v for k,v in report.items() if k != 'records'})
