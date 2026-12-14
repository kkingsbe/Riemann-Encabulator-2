"""Synthesize executable gap filters. No checker code is used in the proposer."""
from .core import G, MAX, INF, PAIRS
from ..library import require


def conflicts(patterns, meter):
    n = MAX*G+1
    masks = [[0]*n for _ in range(n)]
    for a, b in patterns:
        for i in range(n-b):
            masks[i+a][i] |= 1 << (i+b)
    meter.pay('setup', n*n+sum(n-b for _, b in patterns))
    return masks


def program(archive, k, mode, meter):
    """Compile a lower envelope of feasible moves into ordered guarded choices.

    The input archive maps window length to 36 (minimum span, witness) pairs.
    At a state with r gaps left, gap a just taken, try b only if budget
    covers the learned price. No completed query or witness is an answer here.
    """
    require(mode in ('flat', 'basic', 'span', 'first', 'sorted', 'full', 'rank'), 'unknown policy')
    active = {} if mode in ('flat', 'basic') else archive
    ceilings = {i: [cell[0] for cell in row] for i, row in active.items() if i < k}
    plain = {i: min(row) for i, row in ceilings.items()}
    first = {i: [min(row[j:j+G]) for j in range(0, G*G, G)] for i, row in ceilings.items()}
    # Distinct adjacent gaps cost at least three when (0,1,2) is forbidden.
    lower = [r if mode == 'flat' else r+r//2 for r in range(k)]
    for r in range(1, k):
        for i in plain:
            if i <= r:
                lower[r] = max(lower[r], plain[i]+lower[r-i])
    meter.pay('compile', (3*G*G+k)*len(plain)+k)
    code = {}
    for r in range(1, k-1):
        for a in range(1, G+1):
            clauses = []
            for b in range(1, G+1):
                price = b+lower[r-1]
                if mode != 'flat':
                    if a == b:
                        continue
                    price = max(price, lower[r], lower[r+1]-a)
                if mode in ('first', 'full', 'sorted', 'rank'):
                    for i in plain:
                        if i <= r:
                            price = max(price, first[i][b-1]+lower[r-i])
                        if i <= r+1:
                            price = max(price, first[i][a-1]-a+lower[r+1-i])
                if mode in ('full', 'rank'):
                    for i in plain:
                        if i <= r+1:
                            # An exact learned transition. Also valid on any longer
                            # continuation by disjoint addition of a suffix bound.
                            price = max(price, ceilings[i][(a-1)*G+b-1]-a+lower[r+1-i])
                if price <= r*G:
                    clauses.append((price, b))
            if mode in ('sorted', 'rank'):
                clauses.sort()
            code[r, a] = tuple(clauses)
    scans = {'span': 0, 'first': 2, 'sorted': 2}.get(mode, 3)
    meter.pay('compile', (k-2)*G*G*(5+scans*len(plain)))
    return code


def discover(k, code, table, blocked, meter):
    """Branch and bound over increasing sets. Each cell has a separate incumbent."""
    initial = sum(1 << x for x in blocked)
    output = []
    prefix = []
    best = INF
    proof = None

    def visit(x, last, r, banned):
        nonlocal best, proof
        meter.pay('expand', 6)
        choices = code[r, last]
        available = (banned >> x)
        for price, gap in choices:
            meter.pay('guard', 3)
            if x+price >= best or (available >> gap) & 1:
                continue
            y = x+gap
            if r == 1:
                best, proof = y, prefix+[y]
                meter.pay('incumbent', k+1)
                continue
            mask = banned
            row = table[y]
            for z in prefix:
                mask |= row[z]
            meter.pay('propagate', 2*len(prefix)+3)
            prefix.append(y)
            visit(y, gap, r-1, mask)
            prefix.pop()

    for a, b in PAIRS:
        prefix = [0, a, a+b]
        best, proof = INF, None
        meter.pay('prefix', 10)
        deny = initial | table[a][0]
        if not ((initial >> a | deny >> (a+b)) & 1):
            visit(a+b, b, k-2, deny | table[a+b][0] | table[a+b][a])
        output.append([best, proof])
    return output
