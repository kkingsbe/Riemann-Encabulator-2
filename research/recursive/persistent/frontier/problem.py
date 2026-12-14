"""Online problem distribution. Only the current exclusion mask reaches a solver."""
from random import Random
from ..implications.tasks import draw, shape
from ..library import digest, require

N = 10
QUESTIONS = 192
COST_LIMIT = 500_000_000
RATES = (20, 25, 30)
INF = 127


def workload(root, regime='recurring', n=N, length=QUESTIONS):
    graph = draw('route', digest([root, 'network']), n)
    rng = Random(digest([root, 'closures']))
    require(regime in ('recurring', 'uniform'), 'unknown workload')
    odds = [90 if rng.randrange(5) == 0 else 10 for _ in graph['arcs']]
    variants = []
    while len(variants) < length:
        rate = RATES[len(variants) % len(RATES)]
        mask = sum(1 << j for j, (i, v, _) in enumerate(graph['arcs'])
                   if v and rng.randrange(100) < (odds[j] if regime == 'recurring' else rate))
        if mask and mask not in variants:
            variants.append(mask)
    return dict(root=root, regime=regime, graph=graph, shape=shape(graph), variants=variants)


def ordering(items, order):
    if order == 'mixed':
        return items
    require(order == 'grouped', 'bad order')
    return sorted(items, key=lambda bits: (bits.bit_count(), bits))
