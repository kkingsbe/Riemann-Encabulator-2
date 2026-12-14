"""Small trusted checker. No imports from discovery, synthesis or the matcher."""
from collections import Counter
from math import prod

from ..library import digest, require

KIND = 'linear-consequence-v1'
MAX_ROWS = 5
INPUT = dict(type=KIND, parents=[], masks=[], weights=[])
SOURCE = digest(INPUT)


def certify(body, known):
    """Check a universally quantified polynomial identity by coefficient expansion."""
    require(type(body) is dict and set(body) == set(INPUT) and body['type'] == KIND, 'rule format')
    masks, weights, parents = (body[k] for k in ('masks', 'weights', 'parents'))
    require(all(type(v) is list for v in (masks, weights, parents)), 'expected arrays')
    n = len(masks)+1
    require(2 <= n <= MAX_ROWS and len(weights) == n, 'unsupported block')
    require(len(parents) == 2 and all(p in known for p in parents), 'missing premises')
    sizes = [len(known[p]['masks'])+1 for p in parents]
    require(max(sizes) < n <= sum(sizes), 'incompatible ancestry')
    require(all(type(x) is int and 0 < x < 1 << n and x.bit_count() >= 2 for x in masks),
            'invalid incidence')
    expansions = [Counter() for _ in masks]
    for i, polynomial in enumerate(weights):
        require(type(polynomial) is list and 0 < len(polynomial) <= 24, 'empty or oversized weight')
        used = set()
        for term in polynomial:
            require(type(term) is list and len(term) == n and all(type(x) is int for x in term),
                    'malformed monomial')
            sign, *indices = term
            require(sign in (-1, 1) and sorted(indices+[i]) == list(range(n)), 'invalid factors')
            cells = tuple(enumerate(indices))
            require(cells not in used and all(masks[j] & (1 << k) for j, k in cells),
                    'zero or repeated monomial')
            used.add(cells)
            for j, expansion in enumerate(expansions):
                if masks[j] & (1 << i):
                    term_id = tuple(sorted(cells+((j, i),)))
                    expansion[term_id] += sign
    require(all(not any(e.values()) for e in expansions), 'polynomial identity failed')
    return sum(map(len, weights))


def verify_use(body, rows, pivots, multipliers, result):
    """Reconstruct the raw integer combination before any projection or normalization."""
    n = len(body['weights'])
    require(n == len(rows) == len(multipliers) and len(set(pivots)) == len(pivots) == n-1,
            'instance dimensions')
    for j, pivot in enumerate(pivots):
        require(sum(1 << i for i, r in enumerate(rows) if r.get(pivot)) == body['masks'][j],
                'violated support guard')
    for i, poly in enumerate(body['weights']):
        expected = sum(t[0]*prod(rows[k][p] for k, p in zip(t[1:], pivots)) for t in poly)
        require(type(multipliers[i]) is int and multipliers[i] == expected, 'bad multiplier')
    total = Counter()
    for row, c in zip(rows, multipliers):
        for k, a in row.items():
            total[k] += c*a
    require(result and all(type(x) is int and x for x in result.values()) and
            {k: v for k, v in total.items() if v} == result and
            not set(pivots).intersection(result), 'incorrect derived equation')
