"""Development and transfer populations. Path construction never calls a final verifier."""
from collections import defaultdict
from functools import lru_cache
import gzip
import json
from pathlib import Path
from random import Random

from ..codes.truth import REPS, verify
from ..scaling.policy import digest, require

HERE = Path(__file__).resolve().parent
OUT = HERE / 'results'
DEV = frozenset((2, 4, 10, 12, 34, 42, 72, 200))
SHAPES = {11: ((4, 4, 5), (4, 5, 4), (5, 4, 4)), 13: ((5, 5, 5),), 16: ((6, 6, 6),)}
CAP = 128


def read(path):
    return json.loads(path.read_bytes())


@lru_cache(None)
def leaves():
    with gzip.open(HERE/'../codes/results/fit.json.gz') as f:
        small = sorted(tuple(x) for x in json.load(f)['catalogue'])
    large = [tuple(x) for x in read(HERE/'../selection/results/transfer.json')['laws']]
    require(len(small) == 512 and len(large) == 6513, 'input population')
    return tuple(small+large)


def validate_leaves(keys):
    rows = leaves()
    for i in sorted(keys):
        require(verify(*rows[i]), 'bad premise')


def rule_path(path):
    a, b, c = (leaves()[i] for i in path)
    require(a[3] == b[2] and b[3] == c[2] and REPS[a[2]] != REPS[c[3]], 'alignment')
    return (a[2], a[3], b[3], c[3])


def grouped(shapes, training):
    edges, outgoing = defaultdict(list), defaultdict(list)
    for i, (k, f, r, t) in enumerate(leaves()):
        if training and (REPS[r] not in DEV or REPS[t] not in DEV):
            continue
        edges[k, r, t].append(i)
    for (k, r, t), group in edges.items():
        outgoing[k, r].append((t, group))
    pools = defaultdict(list)
    for p, q, w in shapes:
        for (k, r, s), first in sorted(edges.items()):
            if p != k or (REPS[r] in DEV) != training:
                continue
            for t, second in outgoing[q, s]:
                for u, last in outgoing[w, t]:
                    if REPS[r] != REPS[u]:
                        pools[r, u].append((first, second, last))
    return dict(sorted(pools.items()))


def size(blocks):
    return sum(len(a)*len(b)*len(c) for a, b, c in blocks)


def select(blocks, indices):
    offset = 0
    it = iter(indices)
    index = next(it, None)
    for a, b, c in blocks:
        end = offset+len(a)*len(b)*len(c)
        while index is not None and index < end:
            require(index >= offset, 'path ordering')
            i, remainder = divmod(index-offset, len(b)*len(c))
            j, z = divmod(remainder, len(c))
            yield a[i], b[j], c[z]
            index = next(it, None)
        offset = end
    require(index is None, 'path index')


def anchors():
    older = read(HERE/'../certificates/results/counterexamples.json')['examples']
    base = read(HERE/'../depth/results/counterexample.json')
    bridge = tuple(base['path'])
    require([list(leaves()[i]) for i in bridge] == base['leaves'], 'bridge identity')
    cases = []
    for item in older:
        i, j = (512+x for x in item['indices'])
        a, b = leaves()[i], leaves()[j]
        require([a[2], a[3], b[3]] == item['rules'] and a[3] == b[2], 'older identity')
        cases.append((i, j, item['event']))
    require(len(cases) == 14, 'older cases')
    return bridge, cases


def development():
    pool = grouped(((4, 4, 4),), True)
    paths = [p for blocks in pool.values() for p in select(blocks, range(size(blocks)))]
    bridge, older = anchors()
    require(bridge in paths, 'missing positive example')
    paths.remove(bridge)
    paths.insert(0, bridge)
    # Extend each old failure at either end when the small catalogue allows it.
    for i, j, _ in older:
        for x, (k, f, r, t) in enumerate(leaves()[:512]):
            if k != 4 or REPS[r] not in DEV or REPS[t] not in DEV:
                continue
            if leaves()[j][3] == r and REPS[leaves()[i][2]] != REPS[t]:
                paths.append((i, j, x))
            if t == leaves()[i][2] and REPS[r] != REPS[leaves()[j][3]]:
                paths.append((x, i, j))
    paths = list(dict.fromkeys(paths))
    require(all(all(REPS[x] in DEV for x in rule_path(p)) for p in paths), 'family leak')
    return paths


def assessment(k, seed):
    rng = Random(digest([k, seed, 'panel']))
    paths = []
    for pair, blocks in grouped(SHAPES[k], False).items():
        n = size(blocks)
        indices = sorted(rng.sample(range(n), CAP)) if k == 16 and n > CAP else range(n)
        paths.extend(select(blocks, indices))
    require(len(set(paths)) == len(paths), 'duplicate proposal')
    require(all(REPS[rule_path(p)[0]] not in DEV for p in paths), 'source leak')
    return paths


def inventory():
    result = {}
    for k, shapes in SHAPES.items():
        pools = grouped(shapes, False)
        result[str(k)] = dict(population=sum(map(size, pools.values())), pairs=len(pools),
                              sources=sorted({REPS[r] for r, t in pools}),
                              sampled=sum(min(size(b), CAP) if k == 16 else size(b)
                                          for b in pools.values()))
    return result
