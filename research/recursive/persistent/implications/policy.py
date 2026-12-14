"""Pure compilation and conventional relaxation controls."""
from .learn import positions, specialize, HORIZON, G, INF
from .tasks import assumptions
from ..library import require

MODES = ('adjacent', 'local4', 'local6', 'direct8', 'transfer')


def rebuild(k, mask, bill):
    """Direct minimum-width computation on just the target subproblem."""
    tests = [[] for _ in range(k+1)]
    for bit, (i, j, h) in enumerate(positions(k)):
        if mask >> bit & 1:
            tests[h].append((i, j))
    work = len(positions(k))
    cells = []
    for a in range(1, G+1):
        for b in range(1, G+1):
            best = INF
            pts = [0, a, a+b]

            def extend():
                nonlocal work, best
                h = len(pts)
                work += 3
                for d in range(1, G+1):
                    z = pts[-1]+d
                    work += 2
                    if z+k-h >= best:
                        break
                    for i, j in tests[h]:
                        work += 3
                        if z+pts[i] == 2*pts[j]:
                            break
                    else:
                        if h == k:
                            best = z
                            break
                        pts.append(z)
                        extend()
                        pts.pop()
            work += 4
            if not (a == b and tests[2]):
                if k == 2:
                    best = a+b
                else:
                    extend()
            cells.append(best)
    bill.pay('rebuild', work)
    return cells


def compile_moves(q, book, mode, bill, cache=None, unsafe=False):
    """Bounds on future cost, indexed by stage, previous gap and proposed gap."""
    require(mode in MODES, 'bad mode')
    scopes = assumptions(q)
    n = q['length']
    horizon = dict(adjacent=2, local4=4, local6=6).get(mode, HORIZON)
    if cache is None:
        cache = {}
    matrices = {}
    for (t, k), mask in scopes.items():
        if k > horizon:
            continue
        key = mode, k, mask
        bill.pay('scope', len(positions(k))+1)
        if key not in cache:
            if mode == 'transfer' and k >= 3:
                if unsafe:
                    cache[key] = [cell['cap'] for cell in book['bank'][k-3]]
                else:
                    cache[key] = specialize(book, k, mask, bill)
            else:
                cache[key] = rebuild(k, mask, bill)
        matrices[t, k] = cache[key]
    low = [0]*(n+1)
    moves = [None]*n
    for t in reversed(range(n)):
        rows = {}
        for a in (range(1, G+1) if t else (0,)):
            entries = []
            start = t-1 if t else 0
            for b in range(1, G+1):
                future = min(moves[t+1][b]) if t+1 < n else 0
                price = b+future
                for k in range(2, min(horizon, n-start)+1):
                    row = matrices[start, k]
                    m = row[(a-1)*G+b-1] if a else min(row[(b-1)*G:b*G])
                    price = max(price, m-a+low[start+k])
                entries.append(price)
            bill.pay('compile', G*(8+3*(min(horizon, n-start)-1)))
            rows[a] = entries
        moves[t] = rows
        low[t] = min(map(min, rows.values()))
    return moves, matrices
