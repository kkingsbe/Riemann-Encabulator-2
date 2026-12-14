"""Literal-rule path populations. Sampling does not evaluate a composition."""
from collections import defaultdict
from math import prod
from random import Random

from ..conjectures.domain import DEV, REPS, leaves
from ..scaling.policy import digest, require
from .reach import TARGETS

TRAIN = DEV - {72}
PANELS = {'development': ((4, 4, 4, 4), 37904),
          'target15': ((6, 4, 4, 4), 2048), 'target16': ((6, 5, 4, 4), 2048),
          'transfer15': ((6, 4, 4, 4), 32), 'transfer17': ((6, 6, 4, 4), 32),
          'transfer19': ((6, 6, 6, 4), 32)}


def rules(path):
    require(len(path) == 4 and all(type(i) is int and 0 <= i < len(leaves()) for i in path),
            'four catalogue indices')
    a, b, c, d = (leaves()[i] for i in path)
    require(a[3] == b[2] and b[3] == c[2] and c[3] == d[2] and
            REPS[a[2]] != REPS[d[3]], 'alignment or classes')
    return a[2], a[3], b[3], c[3], d[3]


def pools(name):
    shape, _ = PANELS[name]
    edges = defaultdict(list)
    for i, (k, _, r, t) in enumerate(leaves()):
        if name == 'development' and (REPS[r] not in TRAIN or REPS[t] not in TRAIN):
            continue
        edges[k, r, t].append(i)
    out = defaultdict(list)
    for (k, r, t), ids in sorted(edges.items()):
        out[k, r].append((t, ids))
    groups = defaultdict(list)
    for (k, r, s), a in sorted(edges.items()):
        if k != shape[0] or (name.startswith('transfer') and REPS[r] in DEV | {36}):
            continue
        for t, b in out[shape[1], s]:
            for u, c in out[shape[2], t]:
                for v, d in out[shape[3], u]:
                    pair = REPS[r], REPS[v]
                    if pair[0] == pair[1] or (name.startswith('target') and pair not in TARGETS):
                        continue
                    groups[pair if name.startswith('target') else (r, v)].append((a, b, c, d))
    return dict(sorted(groups.items()))


def count(block):
    return prod(map(len, block))


def select(blocks, ranks):
    it = iter(ranks)
    rank = next(it, None)
    offset = 0
    for block in blocks:
        end = offset + count(block)
        while rank is not None and rank < end:
            x, path = rank-offset, []
            require(x >= 0, 'rank order')
            for group in reversed(block):
                x, i = divmod(x, len(group))
                path.append(group[i])
            yield tuple(reversed(path))
            rank = next(it, None)
        offset = end
    require(rank is None, 'index out of bounds')


def sample(name, seed):
    _, cap = PANELS[name]
    rng = Random(digest([name, seed]))
    paths = []
    for blocks in pools(name).values():
        n = sum(map(count, blocks))
        paths.extend(select(blocks, sorted(rng.sample(range(n), cap)) if n > cap else range(n)))
    require(len(set(paths)) == len(paths), 'duplicate')
    return paths


def inventory():
    result = {}
    for name, (shape, cap) in PANELS.items():
        groups = pools(name)
        sizes = [sum(map(count, blocks)) for blocks in groups.values()]
        result[name] = dict(shape=list(shape), sources=sorted({REPS[r] for r, _ in groups}),
                            groups=len(groups), population=sum(sizes),
                            sample=sum(min(cap, n) for n in sizes))
    return result
