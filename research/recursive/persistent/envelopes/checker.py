"""Independent exact decision search. No imports from the proposer or compiler."""
from itertools import combinations

from .core import G, MAX, INF, validate
from ..library import require


def relations(patterns, blocked, meter):
    validate(patterns, blocked)
    triples = {tuple(p) for p in patterns}
    # For each possible distance between the first two points, mark future
    # offsets relative to the second point, not absolute coordinates.
    stop = [0]*(MAX*G+1)
    for left, right in triples:
        stop[left] |= 1 << (right-left)
    meter.pay('check_setup', len(stop)+len(patterns)*3+len(blocked))
    return triples, stop, sum(1 << i for i in blocked)


def verify(k, result, prior, rules, meter):
    """Verify witnesses, then independently refute every cheaper extension.

    Only already certified, shorter, unblocked windows can be used as lemmas.
    The proof search uses no move order, incumbent or generated code from the
    learner. Each prefix is considered under a single immutable cutoff.
    """
    require(type(k) is int and 3 <= k <= MAX and type(result) is list and
            len(result) == G**2 and all(i < k for i in prior), 'invalid proof scope')
    triples, stop, holes = rules
    bound = [None]*(k+1)
    for length in range(2, k):
        h = max((j for j in prior if j <= length), default=0)
        if h:
            bound[length] = [cell[0]+length-h for cell in prior[h]]
    meter.pay('check_index', k*(G*G+len(prior)))
    for index, pair in enumerate(result):
        require(type(pair) is list and len(pair) == 2, 'invalid cell')
        m, w = pair
        a, b = divmod(index, G)
        a, b = a+1, b+1
        require(type(m) is int and (k <= m <= G*k or m == INF), 'invalid bound')
        if m == INF:
            require(w is None, 'infinite bound with witness')
        else:
            require(type(w) is list and len(w) == k+1 and w[:3] == [0, a, a+b]
                    and w[-1] == m and all(type(x) is int and 0 <= x <= G*k and
                    not (holes >> x & 1) for x in w) and
                    all(1 <= y-x <= G for x, y in zip(w, w[1:])), 'bad witness')
            require(not any((y-x, z-x) in triples for x, y, z in combinations(w, 3)),
                    'forbidden triple')
            meter.pay('witness', 4*(k+1)+(k+1)*k*(k-1)//2)
        meter.pay('check_prefix', 10)
        if (a, a+b) in triples or (holes >> a | holes >> (a+b)) & 1:
            continue

        def refute(points, bad):
            x = points[-1]
            remain = k+1-len(points)
            meter.pay('refute', 6+2*(len(points)-1))
            for t in points[:-1]:
                bad |= stop[x-t]
            if not remain:
                raise ValueError('found a cheaper extension')
            limits = bound[remain+1]
            start = (x-points[-2]-1)*G
            for d in range(1, min(G, m-x-remain)+1):
                meter.pay('check_move', 3)
                if bad >> d & 1:
                    continue
                if limits and points[-2]+limits[start+d-1] >= m:
                    continue
                refute(points+(x+d,), bad >> d)

        refute((0, a, a+b), ((holes >> a) | stop[a]) >> b)
