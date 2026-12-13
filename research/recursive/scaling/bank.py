"""Build satisfiable problem statements. No witness enters the editor."""
from functools import lru_cache
import gzip
import json
from random import Random

from ..codes.truth import REPS, verify
from .native import HERE, scan

GATES = (2, 4, 6, 8, 14)
CATALOGUE = HERE.parent / 'codes/results/fit.json.gz'


def gates(size):
    if size == 2:
        return GATES
    if size != 3:
        raise ValueError('expected 2 or 3 inputs')
    # Both bracketings of three adjacent bits, as in Study 4.
    def op(g, a, b):
        return (g >> (2*a + b)) & 1
    triples = [(x >> 2, x >> 1 & 1, x & 1) for x in range(8)]
    return sorted({sum(op(g, op(h, a, b), c) << i if left else op(g, a, op(h, b, c)) << i
                       for i, (a, b, c) in enumerate(triples))
                   for g in GATES for h in GATES for left in (True, False)})


def expand(f, low, g, size):
    table = 0
    for x in range(1 << (size+3)):
        bit = (g >> ((x >> low) & ((1 << size)-1))) & 1
        y = ((x >> (low+size)) << (low+1)) | (bit << low) | (x & ((1 << low)-1))
        table |= ((f >> y) & 1) << x
    return table


def build():
    with gzip.open(CATALOGUE) as src:
        original = [row[1:] for row in json.load(src)['catalogue'] if row[0] == 4]
    parents = {f for f, _, _ in original if all(
        any(((f >> x) ^ (f >> (x ^ d))) & 1 for x in range(16)) for d in (2, 4))}
    bank = {}
    for k in (4, 5, 6):
        if k == 4:
            hits = original
        else:
            shapes = gates(k-3)
            fs = sorted({expand(f, low, g, k-3) for f in parents for low in range(4) for g in shapes})
            hits = scan(k, fs)
        witnesses = {}
        for f, r, s in hits:
            witnesses.setdefault((r, s), f)
        bank[k] = [[r, s, f] for (r, s), f in sorted(witnesses.items()) if verify(k, f, r, s)]
    return bank


@lru_cache(None)
def banks():
    data = json.loads((HERE/'bank.json').read_bytes())
    full = {int(k): {(r, s) for r, s, _ in rows} for k, rows in data.items()}
    common = set.intersection(*full.values())

    def group(pairs):
        return {a: sorted(p for p in pairs if REPS[p[0]] == a)
                for a in sorted({REPS[r] for r, s in pairs})}

    return group(common), {k: group(pairs) for k, pairs in full.items()}, {
        k: group(pairs - common) for k, pairs in full.items()}


def split(seed):
    shared, full, _ = banks()
    rng = Random(seed)
    held = sorted(rng.sample(sorted(shared), 6))
    rest = sorted(set(full[4]) - set(held))
    rng.shuffle(rest)
    return dict(train=rest[:16], adapt=rest[16:24], held=held, other=rest[24:])


def episodes(bank, families, repeats, seed):
    rng = Random(seed)
    return [(*rng.choice(bank[f]), rng.getrandbits(64)) for f in families for _ in range(repeats)]


if __name__ == '__main__':
    actual = build()
    path = HERE/'bank.json'
    if path.exists():
        if actual != {int(k): v for k, v in json.loads(path.read_bytes()).items()}:
            raise ValueError('bank drift')
    else:
        path.write_bytes((json.dumps(actual, sort_keys=True)+'\n').encode())
    shared, all_pairs, extra = banks()
    print('Shared pairs', sum(map(len, shared.values())), 'in', len(shared), 'families', sorted(shared))
    for width in actual:
        print(width, len(actual[width]), 'pairs in', len(all_pairs[width]), 'families,',
              len(extra[width]), 'families with unmatched pairs')
