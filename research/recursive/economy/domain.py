"""Eight-bit source splits and a separate generator of six-bit premises."""
from collections import defaultdict
from functools import lru_cache
from itertools import combinations, product
import json
from random import Random

from ..codes.truth import REPS, verify
from ..routing.catalogue import lemmas
from ..scaling.bank import GATES
from ..scaling.native import scan
from ..scaling.policy import digest, key, require

LIMIT = 16


def pairs_of_maps(laws, k):
    by_source = defaultdict(list)
    for j, (q, g, u, t) in enumerate(laws):
        by_source[u].append(j)
    tasks = defaultdict(list)
    for i, (p, f, r, s) in enumerate(laws):
        for j in by_source[s]:
            q, g, _, t = laws[j]
            if p+q == k+1 and REPS[r] != REPS[t]:
                tasks[r, t].append((i, j))
    return dict(sorted(tasks.items()))


@lru_cache(None)
def original():
    return pairs_of_maps(lemmas(), 8)


@lru_cache(None)
def strata():
    counts = defaultdict(int)
    for (r, _), entries in original().items():
        counts[REPS[r]] += len(entries)
    order = sorted(counts, key=lambda f: (-counts[f], f))
    return [order[i:i+6] for i in range(0, len(order), 6)]


def split(seed):
    rng = Random(seed)
    groups = dict(fit=[], tune=[], held=[])
    for block in strata():
        v = rng.sample(block, 6)
        groups['fit'] += v[:2]
        groups['tune'] += v[2:3]
        groups['held'] += v[3:]
    return groups


def row(laws, recipe):
    (p, f, r, s), (q, g, u, t) = (laws[n] for n in recipe)
    require(s == u and REPS[r] != REPS[t], 'incompatible join')
    return p, f, q, g, r, t


def samples(families, seed, n):
    rng = Random(seed)
    pool = [z for (r, _), choices in original().items() if REPS[r] in families for z in choices]
    return rng.sample(pool, min(n, len(pool)))


def challenge(pool, families, seed):
    rng = Random(seed)
    tasks = [pair for pair in pool if families is None or REPS[pair[0]] in families]
    rng.shuffle(tasks)
    return [(pair, rng.sample(pool[pair], min(LIMIT, len(pool[pair])))) for pair in tasks]


def expand(parent, a, b, g, h):
    # Two disjoint two-bit gates replace two positions of a four-bit map.
    table = 0
    for x in range(64):
        pos = y = 0
        for i in range(4):
            if i == a or i == b:
                bit = ((g if i == a else h) >> ((x >> pos) & 3)) & 1
                pos += 2
            else:
                bit = (x >> pos) & 1
                pos += 1
            y |= bit << i
        table |= ((parent >> y) & 1) << x
    return table


def generate():
    roots = sorted({f for k, f, _, _ in lemmas() if k == 4})
    parents = {}
    for f in roots:
        for a, b in combinations(range(4), 2):
            for g, h in product(GATES, repeat=2):
                parents.setdefault(expand(f, a, b, g, h), (f, a, b, g, h))
    laws = sorted((6, f, r, t) for f, r, t in scan(6, sorted(parents)) if verify(6, f, r, t))
    pool = pairs_of_maps(laws, 11)
    return dict(roots=len(roots), tables=len(parents), laws=laws,
                recipes=[parents[f] for _, f, r, t in laws],
                statements=[[r, t, len(choices)] for (r, t), choices in pool.items()])


@lru_cache(None)
def transfer(path, checksum):
    data = json.loads(path.read_bytes())
    require(digest(data) == checksum, 'transfer bank drift')
    laws = data['laws']
    return laws, pairs_of_maps(laws, 11)
