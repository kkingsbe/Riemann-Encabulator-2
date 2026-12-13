"""Post-study diagnostic. Randomize only the order of the gate recipes."""
from collections import Counter
from functools import lru_cache
from math import lcm, perm

from ..scaling.policy import require
from .audit import scalar
from .proposals import HERE, SIZE, bucket, menu
from .run import load, save, stream, validate

# At most three positions are queried. Pad an early stop with unused gate
# draws. This denominator is common to every possible number of gate slots.
DENOM = lcm(*(perm(g, min(g, 3)) for g in range(SIZE+1)))


def expectation(tree, fixed, gates):
    """Return exact success probability times DENOM, conditional on this task."""
    counts = Counter(gates)
    def visit(position, future, remaining, weight):
        if position < len(fixed):
            value = fixed[position]
            if not value:
                return weight
            if not future:
                return 0
            return next_call(value, future, remaining, weight)
        require(remaining and weight % remaining == 0, 'bad randomization weight')
        total = 0
        for value, count in counts.items():
            if count == 0:
                continue
            share = weight // remaining * count
            if not value:
                total += share
            elif future:
                counts[value] -= 1
                total += next_call(value, future, remaining-1, share)
                counts[value] += 1
        return total

    def next_call(value, future, remaining, weight):
        entry = future[bucket(7, value)]
        if isinstance(entry, int):
            return visit(entry, None, remaining, weight)
        return visit(entry[0], entry[1], remaining, weight)

    return visit(tree[0], tree[1], len(gates), DENOM)


@lru_cache(None)
def distribution(pair, v, aligned):
    items = menu(7, pair, v, aligned)
    offset = sum(len(recipe) == 2 for recipe in items)
    require(all(len(x) == 2 for x in items[:offset]), 'non-prefix composition')
    costs = [scalar(7, pair, item)[0] for item in items]
    return costs[:offset], costs[offset:]


def diagnose():
    out = HERE/'results'
    for stage in ('fit', 'test'):
        validate(out, stage)
    tables = {'original': Counter(), 'aligned': Counter()}
    for f, t in zip(stream(out, 'fit'), stream(out, 'test'), strict=True):
        require(f['i'] == t['i'] and t['deployed'][0], 'unpaired or disabled learner')
        v, tree = f['methods']['adaptive']['spec']
        for r, s, parent, original, aligned in t['panels']['7']:
            early = sum(0 < x[2] <= 509 for x in parent)
            for name, entries in [('original', original), ('aligned', aligned)]:
                sums = tables[name]
                head, tail = distribution((r, s), v, name == 'aligned')
                numerator = expectation(tree, head, tail)
                sums['n'] += len(parent)
                sums['as_run'] += early + (len(parent)-early)*bool(entries[0][1])
                sums['random_numerator'] += early*DENOM + (len(parent)-early)*numerator
                sums['any_winner'] += len(parent) if 0 in head or 0 in tail else early
    return dict(denominator=DENOM, **tables)


if __name__ == '__main__':
    result = diagnose()
    path = HERE/'results/permutation.json'
    if path.exists():
        require(load(path) == result, 'permutation diagnostic drift')
    else:
        save(path, result)
    for key in ('original', 'aligned'):
        data = result[key]
        print(key, data, data['random_numerator']/DENOM/data['n'])
