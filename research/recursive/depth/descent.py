"""Post-run depth-first probe and compact, independently checkable proof witnesses."""
import argparse
from collections import Counter
from functools import lru_cache
from pathlib import Path
from random import Random
from time import perf_counter_ns

from ..codes.truth import verify, REPS
from ..scaling.policy import require, digest
from .run import OUT, archive, catalogue, read, write
from .symbolic import Diagram

# Exploratory order, informed by successful prefixes. Include every outgoing leaf.
ORDER = {4: [107, 182, 69, 73, 105, 67, 75, 103, 180, 183],
         200: [80, 79, 185, 186, 118, 189, 78, 70, 74, 76, 85, 115, 116, 181, 184, 188]}
PILOT = [353, 67, 80, 73, 118]


def descend(rows, prefix, budget=70, limit=18):
    """Follow verified prefixes only, undoing each addition on backtracking."""
    d = Diagram()
    m = d.admit(*rows[prefix[0]])
    for x in prefix[1:]:
        m, status = d.join(m, d.admit(*rows[x]))
        require(status == 'valid', 'bad prefix')
    log = []
    best = prefix

    def visit(parent, prev, path):
        nonlocal best
        if len(path) > len(best):
            best = path
        for i in ORDER[prev.t]:
            if len(log) >= budget or len(best) >= limit:
                return
            tmp = Diagram()
            a = tmp.copy(parent, prev, {})
            child, reason = tmp.join(a, tmp.admit(*rows[i]))
            log.append([path, i, reason, tmp.work])
            if reason == 'valid':
                bank = Diagram()
                next_map = bank.copy(tmp, child, {})
                del tmp
                visit(bank, next_map, path+[i])

    visit(d, m, prefix)
    return best, log


def witness(d, h):
    require(h != 0, 'no witness')
    value = 0
    while h > 1:
        i, lo, hi = d.nodes[h]
        if lo:
            h = lo
        else:
            value |= 1 << i
            h = hi
    return value


def certificate(d, m):
    d.check_identity(m)

    @lru_cache(None)
    def flip(h, bit):
        if h < 2:
            return h
        j, a, b = d.nodes[h]
        if j == bit:
            return d.node(j, b, a)
        return d.node(j, flip(a, bit), flip(b, bit))

    ends = []
    for i in (0, m.k-1):
        altered = flip(m.h, i)
        ends.append(witness(d, d.choose(m.h, d.choose(altered, 0, 1), altered)))
    triples = []
    for z in range(8):
        h = 1
        for i in range(3):
            bit = d.shift(m.h, i)
            h = d.choose(bit, h, 0) if (z >> i) & 1 else d.choose(bit, 0, h)
        triples.append(witness(d, h))
    return dict(map=d.statement(m), ends=ends, triples=triples)


def chain(rows, path):
    d = Diagram()
    prev = None
    records = []
    for i in path:
        m = d.admit(*rows[i])
        if prev is not None:
            m, status = d.join(prev, m)
            require(status == 'valid', 'failed link')
        records.append(dict(leaf=i, **certificate(d, m)))
        prev = m
    outgoing = {}
    for i in ORDER[prev.t]:
        _, result = d.join(prev, d.admit(*rows[i]))
        outgoing[str(i)] = result
    check_chain(rows, records)
    return dict(records=records, outgoing=outgoing)


def scalar(rows, path, x, length):
    for i in path:
        k, f, _, _ = rows[i]
        length -= k-1
        x = sum(((f >> ((x >> j) & ((1 << k)-1))) & 1) << j for j in range(length))
    return x


def check_chain(rows, records):
    """No diagrams. Identity follows by substitution, all side conditions have witnesses."""
    require(bool(records), 'empty proof')
    path = []
    k = 1
    start = end = None
    for rec in records:
        i = rec['leaf']
        require(type(i) is int and 0 <= i < len(rows), 'premise index')
        q, f, r, t = rows[i]
        require(verify(q, f, r, t) and (end is None or r == end), 'bad link')
        start = r if start is None else start
        end = t
        k += q-1
        path.append(i)
        require([k, start, end] == rec['map'][:3] and REPS[start] != REPS[end], 'statement')
        require(scalar(rows, path, 0, k) == 0 and len(rec['ends']) == 2, 'shape')
        for bit, x in zip((0, k-1), rec['ends'], strict=True):
            require(0 <= x < 1 << k and scalar(rows, path, x, k) !=
                    scalar(rows, path, x ^ (1 << bit), k), 'inactive endpoint')
        require(len(rec['triples']) == 8, 'triple count')
        for v, x in enumerate(rec['triples']):
            require(0 <= x < 1 << (k+2) and scalar(rows, path, x, k+2) == v, 'triple')
    return k


def probe(out):
    rows = catalogue()
    for t, order in ORDER.items():
        require(sorted(order) == [i for i, row in enumerate(rows) if row[2] == t], 'leaf order')
    data = archive(out)
    parents = {x: (i, j) for log in data['waves'] for i, j, status, x, _ in log if status == 'new'}

    def leaves(x):
        if x < len(rows):
            return [x]
        a, b = parents[x]
        return leaves(a)+leaves(b)

    pool = [x for _, _, status, x, _ in data['waves'][4] if status == 'new']
    samples = Random(447).sample(pool, 100)
    traces, best = [], []
    levels, counts = Counter(), Counter()
    for i in samples:
        prefix = leaves(i)
        require(len(prefix) == 6, 'prefix length')
        path, log = descend(rows, prefix)
        if len(path) > len(best):
            best = path
        traces.append(dict(id=i, path=path, proposals=len(log), digest=digest(log)))
        levels[str(len(path)-1)] += 1
        counts.update(row[2] for row in log)
    return dict(pilot=chain(rows, PILOT), longest=chain(rows, best), traces=traces,
                depths=dict(levels), proposals=counts.total(), counts=dict(counts))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, nargs='?', default=OUT)
    out = parser.parse_args().out
    start = perf_counter_ns()
    result = probe(out)
    file = out/'descent.json'
    if file.exists():
        require(read(file) == result, 'depth probe drift')
    else:
        write(file, result)
    print(result['depths'], result['counts'], result['longest']['outgoing'],
          'seconds', (perf_counter_ns()-start)/1e9)
