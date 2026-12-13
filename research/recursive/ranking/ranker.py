"""Fit a residual-conditioned ordering and its feedback-free counterpart."""
from itertools import combinations
from random import Random

from ..routing.policy import features
from ..scaling.policy import key
from .proposals import SIZE, bucket

POSITIONS = tuple(range(SIZE))
TRIPLES = tuple(combinations(POSITIONS, 3))
BANDS = range(5)
PRIOR = 4


def masks(rows):
    return [sum(1 << i for i, row in enumerate(rows) if not row[j]) for j in POSITIONS]


def order(wins):
    """Exact best three fixed positions, then earliest success on prefixes."""
    a, b, c = max(TRIPLES, key=lambda v: (wins[v[0]] | wins[v[1]] | wins[v[2]]).bit_count())
    idx = [a, b, c]
    first = max(idx, key=lambda j: wins[j].bit_count())
    idx.remove(first)
    idx.sort(key=lambda j: -(wins[j] & ~wins[first]).bit_count())
    return [first, *idx]


def tree(rows, wins, first, shuffle=None):
    """After observing an error, maximize conditional coverage of remaining calls."""
    def observations(j):
        cases = [i for i, row in enumerate(rows) if row[j]]
        values = [bucket(6, rows[i][j]) for i in cases]
        if shuffle is not None:
            Random(key(shuffle, j)).shuffle(values)
        groups = [0]*5
        for i, b in zip(cases, values):
            groups[b] |= 1 << i
        return groups

    remain = ((1 << len(rows))-1) & ~wins[first]
    options = [j for j in POSITIONS if j != first]
    unions = [(wins[a] | wins[b], a, b) for a, b in combinations(options, 2)]
    branches = []
    for subset in observations(first):
        def support(solved):
            return (solved & subset).bit_count()*remain.bit_count() + PRIOR*(solved & remain).bit_count()

        _, a, b = max(unions, key=lambda entry: support(entry[0]))
        second = max((a, b), key=lambda j: support(wins[j]))
        available = [j for j in options if j != second]
        misses = remain & ~wins[second]
        same_first = subset & misses
        thirds = []
        for observed in observations(second):
            matches = same_first & observed

            def credit(j):
                # Four pseudo-observations from the surviving population.
                # Back off to first-error support when a path has no examples.
                prior = ((wins[j] & same_first).bit_count()*misses.bit_count()
                         + PRIOR*(wins[j] & misses).bit_count())
                weight = (same_first.bit_count()+PRIOR)*misses.bit_count()
                return (wins[j] & matches).bit_count()*weight + PRIOR*prior

            thirds.append(max(available, key=credit))
        branches.append([second, thirds])
    return [first, branches]


def fit(tasks, rows, seed):
    wins = masks(rows)
    fixed = order(wins)
    freq = sorted(POSITIONS, key=lambda j: -wins[j].bit_count())[:3]
    memory = [[features(6, *p), sorted(POSITIONS, key=lambda j: row[j])[:3]]
              for p, row in zip(tasks, rows) if 0 in row]
    return dict(adaptive=tree(rows, wins, fixed[0]), fixed=fixed,
                shuffled=tree(rows, wins, fixed[0], seed), frequency=freq,
                memory=memory, random=seed, combined=[0, 1, 2])


def selector(arm, model, k, pair):
    """Only the tried positions and their checked losses enter this function."""
    if arm in ('adaptive', 'shuffled'):
        def choose(history):
            if not history:
                return model[0]
            if any(cost == 0 for _, cost in history):
                # Pad after a win. All calls still count and are checked.
                return next(j for j in POSITIONS if all(i != j for i, _ in history))
            second, thirds = model[1][bucket(k, history[0][1])]
            return second if len(history) == 1 else thirds[bucket(k, history[1][1])]
        return choose
    if arm == 'memory':
        x = features(k, *pair)
        def distance(item):
            return sum(abs(v-w) for v, w in zip(item[0], x))
        seq = min(model, key=distance)[1] if model else [0, 1, 2]
    elif arm == 'random':
        seq = Random(key(model, k, *pair)).sample(POSITIONS, 3)
    elif arm in ('combined', 'fixed', 'frequency', 'masked'):
        seq = model
    else:
        raise ValueError('unknown arm')
    return lambda history: seq[len(history)]
