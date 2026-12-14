"""Two exact optimizers sharing only the proposal interface and accounting."""
from .policy import compile_moves
from .learn import INF, G
from ..envelopes.core import Meter
from ..library import digest


def route(q, moves, bill):
    n = q['length']
    graph = [[] for _ in range(n+1)]
    incoming = [INF]*(n+1)
    for i, j, toll in q['arcs']:
        graph[i].append((toll, j))
        incoming[j] = min(incoming[j], toll)
    for row in graph:
        row.sort()
    bill.pay('graph', len(q['arcs'])*5)
    best = INF
    witness = None
    path = [0]
    paid = [0]

    def extend(u, seen, last, floor):
        nonlocal best, witness
        t = len(path)-1
        amount = paid[-1]
        bill.pay('node', 5)
        bound = moves[t][last]
        for cost, v in graph[u]:
            bill.pay('choice', 4)
            price = amount+cost
            if price+n-t-1 >= best:
                break
            if (seen >> v) & 1:
                continue
            bill.pay('guard', 4)
            rest = floor-incoming[v]
            if price+rest >= best or amount+bound[cost-1] >= best:
                continue
            for d in range(1, (t+1)//2+1):
                bill.pay('relation', 3)
                if price+paid[t+1-2*d] == 2*paid[t+1-d]:
                    break
            else:
                if t+1 == n:
                    best, witness = price, path+[v]
                    bill.pay('incumbent', n+1)
                    break
                path.append(v)
                paid.append(price)
                extend(v, seen | (1 << v), cost, rest)
                paid.pop()
                path.pop()

    extend(0, 1, 0, sum(incoming[1:]))
    return [best, witness]


def tree(q, moves, bill):
    n, tags, branches = q['length'], q['landmarks'], q['leaves']
    best = INF
    witness = None
    pts = [0]
    labels = []

    def attach(j, cost, used):
        nonlocal best, witness
        bill.pay('node', 5)
        for d in range(1, G+1):
            bill.pay('choice', 4)
            if cost+d+len(branches)-j-1 >= best:
                break
            new = []
            for a, mask in zip(tags, used):
                bill.pay('relation', 5)
                bit = 1 << (d+abs(pts[a]-pts[branches[j]]))
                if mask & bit:
                    break
                new.append(mask | bit)
            else:
                if j+1 == len(branches):
                    best, witness = cost+d, labels+[d]
                    bill.pay('incumbent', len(witness))
                    break
                labels.append(d)
                attach(j+1, cost+d, new)
                labels.pop()

    def spine(t, last, used):
        bill.pay('node', 5)
        x = pts[-1]
        if t == n:
            seen = [sum(1 << abs(pts[j]-v) for v in pts) for j in tags]
            bill.pay('branch', len(tags)*len(pts)*4)
            attach(0, x, seen)
            return
        bound = moves[t][last]
        for b in range(1, G+1):
            bill.pay('choice', 4)
            y = x+b
            if y+n-t-1+len(branches) >= best:
                break
            bill.pay('guard', 4)
            if x+bound[b-1]+len(branches) >= best:
                continue
            for j in tags:
                if j > t:
                    continue
                bill.pay('relation', 4)
                target = 2*pts[j]-y
                if target >= 0 and (used >> target) & 1:
                    break
            else:
                pts.append(y)
                labels.append(b)
                spine(t+1, b, used | (1 << y))
                labels.pop()
                pts.pop()
    spine(0, 0, 1)
    return [best, witness]


def solve(q, book, mode, cache=None, unsafe=False):
    meter = Meter(100_000_000)
    moves, matrices = compile_moves(q, book, mode, meter, cache, unsafe)
    proof = [[t, k, row] for (t, k), row in matrices.items()]
    result = (route if q['family'] == 'route' else tree)(q, moves, meter)
    return dict(result=result, proof=digest(proof), moves=digest(moves), parts=dict(meter.parts),
                total=meter.total, nodes=meter.parts['node']//5)
