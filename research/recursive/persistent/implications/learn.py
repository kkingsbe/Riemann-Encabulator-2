"""Forget the source offset assumptions by deriving conditional clauses.

There are no target imports. Each cheaper word demands at least one of
its midpoint equalities be excluded. Only minimal such conditions survive.
"""
from collections import Counter
from functools import lru_cache
from itertools import combinations
from pathlib import Path

from ..envelopes.core import G, INF
from ..envelopes.engine import restart, unpack
from ..library import require, digest, encode

SOURCE = Path(__file__).resolve().parent.parent/'envelopes'/'results'/'example'
HORIZON = 8


@lru_cache(None)
def positions(k):
    return tuple(combinations(range(k+1), 3))


def cheaper(k, a, b, cap, indices, stats):
    # Enumerate cheap words by extension, accumulating midpoint violations.
    seen = {}
    path = [0, a, a+b]
    rank = {x: i for i, x in enumerate(path)}

    def visit(conflicts):
        n = len(path)
        stats['prefixes'] += 1
        if n == k+1:
            stats['counterexamples'] += 1
            if conflicts not in seen or seen[conflicts][-1] > path[-1]:
                seen[conflicts] = path.copy()
            return
        for x in range(path[-1]+1, min(path[-1]+G+1, cap-(k-n))):
            mask = conflicts
            for j in range(1, n):
                start = 2*path[j]-x
                if start in rank:
                    mask |= indices[rank[start], j, n]
            path.append(x)
            rank[x] = n
            visit(mask)
            del rank[x]
            path.pop()

    visit(indices[0, 1, 2] if a == b else 0)
    return seen


def bits(mask):
    while mask:
        low = mask & -mask
        yield low.bit_length()-1
        mask ^= low


@lru_cache(None)
def centers(k):
    return tuple(sum(1 << i for i, (_, m, _) in enumerate(positions(k)) if m == j)
                 for j in range(1, k))


def index_centers(cell, k):
    # Cache unions over whole centers. Membership still requires every
    # corresponding side condition, in every new window.
    for group in centers(k):
        union = 0
        for j in bits(group):
            union |= cell['planes'][j]
        cell['planes'].append(union)


def prune(seen, size, stats):
    # Bit i of planes[t] records whether obstruction i contains triple t.
    # For each new word, find any cheaper, already retained subset.
    planes = [0]*size
    reps = []
    for mask in sorted(seen, key=lambda x:(seen[x][-1], x.bit_count(), x)):
        candidates = (1 << len(reps))-1
        for j in bits(((1 << size)-1) ^ mask):
            stats['subset_tests'] += 1
            candidates &= ~planes[j]
            if not candidates:
                break
        if candidates:
            continue
        for j in bits(mask):
            planes[j] |= 1 << len(reps)
        reps.append(seen[mask])
    stats['clauses'] += len(reps)
    return dict(planes=planes, prices=[w[-1] for w in reps]), reps


def learn():
    source = restart(SOURCE)
    bank, proofs, stats = [], [], Counter()
    for k, row in unpack(source).items():
        if k > HORIZON:
            break
        indices = {triple: 1 << i for i, triple in enumerate(positions(k))}
        cells, evidence = [], []
        for index, (cap, _) in enumerate(row):
            a, b = divmod(index, G)
            seen = cheaper(k, a+1, b+1, cap, indices, stats)
            cell, reps = prune(seen, len(indices), stats)
            index_centers(cell, k)
            cells.append(dict(**cell, cap=cap))
            evidence.append(reps)
        bank.append(cells)
        proofs.append(evidence)
    frozen = dict(source=digest(source), bank=bank)
    stats['book_bytes'] = len(encode(frozen))
    return dict(frozen=frozen, proofs=proofs, stats=dict(stats))


def specialize(book, k, hypotheses, bill):
    """Interpret the frozen implications. No combinatorial search or updates."""
    require(3 <= k <= HORIZON and 0 <= hypotheses < (1 << len(positions(k))), 'bad scope')
    for i, group in enumerate(centers(k), len(positions(k))):
        if hypotheses & group == group:
            hypotheses ^= group
            hypotheses |= 1 << i
    wanted = tuple(bits(hypotheses))
    answer = []
    work = len(wanted)+3*k
    for cell in book['bank'][k-3]:
        covered = 0
        for j in wanted:
            covered |= cell['planes'][j]
        # The low zero bit is the first word not ruled out by the hypotheses.
        i = (covered ^ (covered+1)).bit_length()-1
        labels = cell['prices']
        answer.append(labels[i] if i < len(labels) else cell['cap'])
        work += (len(wanted)+3)*max(1, (len(labels)+63)//64)+2
    bill.pay('specialize', work)
    return answer
