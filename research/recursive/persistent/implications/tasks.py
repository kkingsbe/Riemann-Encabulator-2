"""Structural partitions and checked hypotheses about subpaths."""
from random import Random

from .learn import positions, HORIZON, G
from ..library import require, digest

FAMILIES = ('route', 'tree')


def draw(family, seed, size):
    rng = Random(seed)
    if family == 'route':
        # Keep a directed cycle. Additional arcs have independently sampled tolls.
        n = size+1
        arcs = [[i, j, rng.randint(1, G)] for i in range(n) for j in range(n)
                if i != j and ((i+1) % n == j or rng.random() < .83)]
        return dict(family=family, length=size, arcs=arcs)
    require(family == 'tree', 'unknown family')
    leaves = sorted(rng.sample(range(2, size-1), rng.choice([1, 2])))
    unmarked = set(rng.sample(range(1, size), 3))
    return dict(family=family, length=size, leaves=leaves,
                landmarks=[i for i in range(1, size) if i not in unmarked])


def shape(q):
    """Conservative signatures. Even a collision between nonisomorphic inputs is discarded."""
    n = q['length']
    if q['family'] == 'route':
        indeg = [0]*(n+1)
        outdeg = indeg.copy()
        for i, j, _ in q['arcs']:
            indeg[j] += 1
            outdeg[i] += 1
        return digest(['directed', sorted(zip(indeg, outdeg))])
    # Attachments are internal. The spine is the unique diameter path.
    tags = [(i in q['leaves'], i in q['landmarks']) for i in range(n+1)]
    return digest(['tree', min(tags, tags[::-1])])


def check(q):
    n = q['length']
    require(type(n) is int and 8 <= n <= 16, 'bad length')
    if q['family'] == 'route':
        edges = set()
        for i, j, w in q['arcs']:
            require(all(type(x) is int for x in (i, j, w)) and 0 <= i <= n and 0 <= j <= n
                    and i != j and 1 <= w <= G and (i, j) not in edges, 'invalid edge')
            edges.add((i, j))
        require(all((i, (i+1) % (n+1)) in edges for i in range(n+1)), 'missing cycle')
        return
    require(q['family'] == 'tree', 'unknown question')
    for values, lo in ((q['leaves'], 2), (q['landmarks'], 1)):
        require(values and values == sorted(set(values)) and
                all(type(i) is int and lo <= i <= n-lo for i in values), 'bad tree')
    require(len(q['leaves']) <= 2 and len(q['landmarks']) < n-1, 'invalid tag count')


def assumptions(q):
    """A sufficient forbidden midpoint mask for each path window."""
    check(q)
    out = {}
    for k in range(2, HORIZON+1):
        for t in range(q['length']-k+1):
            mask = 0
            for b, (i, j, h) in enumerate(positions(k)):
                denied = j-i == h-j if q['family'] == 'route' else t+j in q['landmarks']
                if denied:
                    mask |= 1 << b
            out[t, k] = mask
    return out
