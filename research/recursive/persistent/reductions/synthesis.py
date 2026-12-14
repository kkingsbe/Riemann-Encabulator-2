"""Learn sparse row multipliers by equating coefficients of unknown polynomials."""
from collections import defaultdict
from functools import lru_cache
from itertools import permutations

from .checker import KIND, MAX_ROWS


@lru_cache(maxsize=4096)
def canonical(masks):
    """Forget field labels, equation numbers, column names, and row order."""
    n = len(masks)+1
    def rename(row_order):
        changed = [sum(1 << j for j, i in enumerate(row_order) if mask & (1 << i))
                   for mask in masks]
        columns = sorted(range(n-1), key=changed.__getitem__)
        return tuple(changed[j] for j in columns), row_order, tuple(columns)
    return min(map(rename, permutations(range(n))))


def synthesize(masks, parents):
    """Solve the homogeneous coefficient constraints in a multilinear template.

    Unknowns multiply square-free products using one cell per pivot, omitting
    the row to which the multiplier applies. Identical products in each
    projected coordinate must have coefficients summing to zero.
    """
    n = len(masks)+1
    if not 2 <= n <= MAX_ROWS:
        return None
    equations = defaultdict(list)
    unknowns = []
    for order in permutations(range(n)):
        i, *picks = order
        if not all(mask & (1 << k) for mask, k in zip(masks, picks)):
            continue
        unknowns.append(order)
        for j, mask in enumerate(masks):
            if mask & (1 << i):
                factors = tuple((k,) if col != j else tuple(sorted([i, k]))
                                for col, k in enumerate(picks))
                equations[factors].append(order)
    graph = defaultdict(list)
    for terms in equations.values():
        if len(terms) != 2:
            return None
        a, b = terms
        graph[a].append(b)
        graph[b].append(a)
    signs = {}
    for u in unknowns:
        if u in signs:
            continue
        signs[u] = 1
        todo = [u]
        while todo:
            v = todo.pop()
            for other in graph[v]:
                if other not in signs:
                    signs[other] = -signs[v]
                    todo.append(other)
                elif signs[other] != -signs[v]:
                    return None
    weights = [[] for _ in range(n)]
    for order in unknowns:
        weights[order[0]].append([signs[order], *order[1:]])
    if not all(weights):
        return None
    return dict(type=KIND, parents=list(parents), masks=list(masks), weights=weights)
