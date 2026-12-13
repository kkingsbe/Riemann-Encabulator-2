"""Run frozen constructors on fresh problems. Tapes are common to every arm."""
from functools import lru_cache

import numpy as np

from ..codes.truth import REPS
from ..library.tools import transfer
from ..scaling.policy import key
from .policy import ARMS, bank, episodes, pairs, route, tail_win

N, REPEATS, MINIMUM = 1024, 4, 60
PANELS = ('main', 'wide', 'outside', 'new')


@lru_cache(None)
def exclusive():
    return {REPS[r] for r, _ in bank()[7]} - {REPS[r] for r, _ in bank()[6]}


def export(fit):
    methods = {a: [m['model'], m['variant'], m['accepted']] for a, m in fit['methods'].items()}
    return fit['i'], fit['groups']['held'], methods


def test(args):
    (i, families, methods), master = args
    blocks = {}
    for k in (6, 7):
        held = set(families) | (exclusive() if k == 7 else set())
        tasks = pairs(k, held)
        raw = episodes(k, tasks, key(master, i, k), REPEATS)
        records = []
        for j, (r, t) in enumerate(tasks):
            tools = [route(a, *methods[a][:2], k, r, t) for a in ARMS]
            records.append([r, t, raw[j*REPEATS:(j+1)*REPEATS], tools])
        blocks[str(k)] = records
    return dict(i=i, deployed=[methods[a][2] for a in ARMS], blocks=blocks)


def scores(row):
    out = {}
    six = set(bank()[6])
    old = set(transfer())
    for panel in PANELS:
        k = 6 if panel in ('main', 'outside') else 7
        data = row['blocks'][str(k)]
        if panel == 'outside':
            data = [z for z in data if tuple(z[:2]) in old]
        if panel == 'new':
            data = [z for z in data if tuple(z[:2]) not in six]
        n = len(data)*REPEATS
        base = sum(p[0] == 0 for _, _, group, _ in data for p in group)
        block = out[panel] = dict(n=n, expert=base)
        for j, a in enumerate(ARMS):
            accepted = row['deployed'][j]
            raw = sum(tail_win(p, results[j][1]) for _, _, group, results in data for p in group)
            gain = raw-base if accepted else 0
            block[a] = dict(useful=100*gain >= MINIMUM*n, gain=gain, accepted=accepted,
                            raw=raw, harm=gain < 0, two=100*gain >= 2*n,
                            compose=sum(z[3][j][0] in ('one', 'five', 'combined', 'compose') for z in data),
                            verified=sum(bool(z[3][j][1][0]) for z in data))
    return out


def summary(records):
    sub = [x['main'] for x in records]
    comparisons = [('learned', a) for a in ARMS[1:]]+[
        ('flexible', 'constant'), ('flexible', 'combined')]
    rate = np.asarray([[int(x[a]['useful'])-int(x[b]['useful']) for a, b in comparisons]
                       for x in sub], dtype=np.int64)
    # Fixed point at a billionth of a solve fraction makes summation exact
    # across processor architectures and whole-run bootstrap draws.
    scale = 10**9
    gains = np.asarray([[round(scale*(x[a]['gain']-x[b]['gain'])/x['n']) for a, b in comparisons]
                        for x in sub], dtype=np.int64)
    mat = np.concatenate((rate, gains), axis=1)
    rng = np.random.default_rng(80214)
    boot = np.concatenate([mat[rng.integers(len(mat), size=(100, len(mat)))].mean(axis=1)
                           for _ in range(200)])
    alpha = .025 / mat.shape[1]
    bounds = np.quantile(boot, [alpha, 1-alpha], axis=0)
    result = dict(n=len(records), threshold=MINIMUM, alpha=alpha)
    for metric, offset, denom in [('useful', 0, 1), ('mean', len(comparisons), scale)]:
        result[metric] = {}
        for j, (a, b) in enumerate(comparisons, start=offset):
            result[metric][a+'-'+b] = dict(effect=float(mat[:, j].mean())/denom,
                    interval=(bounds[:, j]/denom).tolist(), wins=int((mat[:, j] > 0).sum()),
                    losses=int((mat[:, j] < 0).sum()), passed=bool(bounds[0, j] > 0))
    for panel in PANELS:
        agg = [x[panel] for x in records]
        result[panel] = dict(n=sum(x['n'] for x in agg), expert=sum(x['expert'] for x in agg))
        for a in ARMS:
            result[panel][a] = {v: sum(x[a][v] for x in agg) for v in agg[0][a]}
    result['advance'] = (all(result[m]['learned-'+a]['passed'] for m in ('mean', 'useful')
                             for a in ARMS[1:])
                         and all(result[p]['learned']['gain'] > 0 for p in PANELS)
                         and all(result['wide']['learned']['gain'] > result['wide'][a]['gain']
                                 for a in ARMS[1:]))
    return result
