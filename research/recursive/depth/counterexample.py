"""Scalar check of the rule pair that escapes the strict proof library."""
import argparse
from pathlib import Path

from ..codes.truth import REPS, verify
from ..scaling.policy import require
from .descent import scalar
from .run import OUT, archive, catalogue, read, write


def inspect(rows, path):
    k = 1 + sum(rows[i][0]-1 for i in path)
    r, t = rows[path[0]][2], rows[path[-1]][3]
    require(2 <= k <= 10 and all(verify(*rows[i]) for i in path), 'input')
    require(all(rows[i][3] == rows[j][2] for i, j in zip(path, path[1:])), 'middle')
    table = [scalar(rows, path, i, k) for i in range(1 << k)]
    require(table[0] == 0, 'zero')
    require(all(any(v != table[i ^ bit] for i, v in enumerate(table))
                for bit in (1, 1 << (k-1))), 'support')
    reached = set()
    for x in range(4 << k):
        word = scalar(rows, path, x, k+2)
        y = sum(((r >> ((x >> j) & 7)) & 1) << j for j in range(k))
        require(table[y] == ((t >> word) & 1), 'update violation')
        reached.add(word)
    packed = sum(v << i for i, v in enumerate(table))
    return dict(width=k, pair=[r, t], equivalent=REPS[r] == REPS[t], missing=sorted(set(range(8))-reached),
                words=4 << k, table=hex(packed))


def analyze(out):
    rows = catalogue()
    graph = archive(out)
    pairs = {(r, t) for k, r, t, _ in graph['maps']}
    bounds = read(out/'bounds.json')
    require(len(pairs) == bounds['bound']['pairs'], 'incomplete lower bound')
    extra = [(pair, path) for pair, path in bounds['flat']['witnesses'] if tuple(pair) not in pairs]
    require(len(extra) == 1, 'unexpected number of counterexamples')
    pair, path = extra[0]
    first = inspect(rows, path[:2])
    last = inspect(rows, path[1:])
    whole = inspect(rows, path)
    require(whole['pair'] == pair and not whole['equivalent'] and not whole['missing'], 'final proof')
    require(not first['equivalent'] and first['missing'] == [7] and
            last['equivalent'] and not last['missing'], 'intermediate obligations')
    return dict(path=path, leaves=[list(rows[i]) for i in path], first=first, last=last, whole=whole)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, nargs='?', default=OUT)
    out = parser.parse_args().out
    result = analyze(out)
    file = out/'counterexample.json'
    if file.exists():
        require(read(file) == result, 'counterexample drift')
    else:
        write(file, result)
    print(result)
