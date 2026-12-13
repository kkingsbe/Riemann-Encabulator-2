"""Learn a static ranking and a correction conditional on a failed check."""
from functools import lru_cache
import numpy as np

from ..routing.policy import VARIANTS, pairs
from ..scaling.policy import require
from .checker import query
from .domain import candidates
from .features import canonical, evidence, layout, relations

SCALE = 1_000_000
REL = 16


@lru_cache(2000)
def observations(pair, v):
    return tuple(query(6, pair, item)[0] for item in candidates('main', pair, v))


@lru_cache(40)
def statistics(family):
    """Only called for fit families. Pool sufficient statistics, never targets, across runs."""
    a = b = None
    for pair in pairs(6, [family]):
        for v in range(VARIANTS):
            items = candidates('main', pair, v)
            obs = dict(zip(items, observations(pair, v)))
            order = canonical(items)
            x = layout(6, pair, order)[0]
            y = [int(obs[z][0] == 0) for z in order]
            data = np.column_stack((x, y)).astype(float)
            if a is None:
                d = x.shape[1]+1
                a = np.zeros((d, d))
                b = np.zeros((d+9*REL, d+9*REL))
            a += data.T @ data
            misses = [j for j, solved in enumerate(y) if not solved]
            if not misses:
                continue
            # Each row is one possible transition after a failed check.
            ev = np.array([evidence(6, obs[order[j]]) for j in misses], dtype=np.int16)
            rel = np.array([relations(6, pair, order, j) for j in misses])
            products = (ev[:, None, :, None]*rel[:, :, None, :]).reshape(len(misses), len(y), -1)
            keep = np.arange(len(y))[None, :] != np.array(misses)[:, None]
            transition = np.column_stack((np.tile(x, (len(misses), 1))[keep.ravel()],
                                          products[keep]/8, np.tile(y, len(misses))[keep.ravel()]))
            b += transition.T @ transition
    return a, b


def solve(gram, d):
    indices = [*range(d), -1]
    sub = gram[np.ix_(indices, indices)]
    n = sub[0, 0]/64
    require(n > 0, 'no training rows')
    beta = np.linalg.solve(sub[:-1, :-1]+np.eye(d)*(.125*n), sub[:-1, -1])
    return np.rint(SCALE*beta).astype(np.int64).tolist()


def learn(families):
    static, conditional = (sum(parts) for parts in zip(*(statistics(f) for f in families)))
    d = len(static)-1
    prior = solve(static, d)
    return dict(static=[prior, []], structural=[prior, solve(conditional, d+9*REL)],
                severity=[prior, solve(conditional, d+4*REL)])


@lru_cache(128)
def pack(prior, correction):
    d = len(prior)
    base = np.asarray(prior, dtype=np.int64)
    if not correction:
        return base, None, None
    after = np.asarray(correction, dtype=np.int64)
    return base, 8*(base+2*after[:d]), after[d:].reshape(-1, REL)


def ranker(model, k, pair, items):
    """Receives public recipes and, at each call, reports on previous attempts only."""
    prior, update, weights = pack(*map(tuple, model))
    ordered = canonical(items)
    x = layout(k, pair, ordered)[0]
    initial = x @ prior
    changed = []

    def choose(history):
        used = [ordered.index(items[j]) for j, _ in history]
        if not history or weights is None:
            scores = initial.copy()
        elif any(not report[0] for _, report in history):
            scores = np.zeros_like(initial)
        else:
            # Equal weight for each observed failure. Iterate once in evaluation order.
            require(len(changed)+1 == len(history), 'missing observation')
            ev = evidence(k, history[-1][1])[:len(weights)]
            rel = relations(k, pair, ordered, used[-1])
            changed.append(rel @ (ev @ weights))
            scores = len(history)*(x @ update) + 2*sum(changed)
        scores[used] = np.iinfo(np.int64).min
        return items.index(ordered[int(scores.argmax())])
    return choose
