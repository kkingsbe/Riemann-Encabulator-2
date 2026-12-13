"""Blind evaluation of frozen methods, including a paired permutation of each menu."""
from random import Random
import numpy as np

from ..ranking.proposals import hit
from ..routing.policy import episodes
from ..scaling.policy import key, require
from .domain import held_pairs, statements
from .policy import ARMS, IDENTITY, STRESS, play

N, REPEATS = 1024, 4
PANELS = ('main', 'wide', 'double')
OUTPUTS = (*PANELS, 'new')


def export(fit):
    frozen = [[fit['methods'][a][field] for field in ('spec', 'accepted')] for a in ARMS]
    return fit['i'], fit['groups']['held'], frozen


def permutation(master, i, panel, pair):
    return tuple(Random(key(master, i, panel, *pair)).sample(IDENTITY, len(IDENTITY)))


def test(args):
    (i, held, frozen), master = args
    panels = {}
    for panel in PANELS:
        tasks = held_pairs(panel, held)
        k = 6 if panel == 'main' else 7
        raw = episodes(k, tasks, key(master, i, panel), REPEATS)
        block = []
        for j, p in enumerate(tasks):
            methods = [play(panel, p, a, spec) for a, (spec, _) in zip(ARMS, frozen)]
            perm = permutation(master, i, panel, p)
            stress = [play(panel, p, a, frozen[ARMS.index(a)][0], perm) for a in STRESS]
            require(stress[0] == methods[0], 'recipe permutation changed a structural decision')
            require(methods[0][0][0] == methods[2][0][0], 'mask changed first action')
            block.append([*p, raw[REPEATS*j:REPEATS*(j+1)], methods, stress])
        panels[panel] = block
    return dict(i=i, deployed=[z[1] for z in frozen], panels=panels)


def scores(row):
    out = {}
    six = set(statements('main'))
    for panel in OUTPUTS:
        block = row['panels']['wide' if panel == 'new' else panel]
        if panel == 'new':
            block = [z for z in block if tuple(z[:2]) not in six]
        n = len(block)*REPEATS
        base = sum(x[0] == 0 for z in block for x in z[2])
        group = out[panel] = dict(n=n, expert=base)
        for j, a in enumerate(ARMS):
            raw = sum(hit(x, z[3][j]) for z in block for x in z[2])
            accepted = row['deployed'][j]
            gain = raw-base if accepted else 0
            group[a] = dict(raw=raw, gain=gain, accepted=accepted, harm=gain < 0,
                            two=100*gain >= 2*n, useful=2*gain >= n, sixty=5*gain >= 3*n,
                            first=sum(z[3][j][0][0][1] == 0 for z in block),
                            proved=sum(bool(z[3][j][1]) for z in block))
        for j, a in enumerate(STRESS):
            raw = sum(hit(x, z[4][j]) for z in block for x in z[2])
            gain = raw-base if group[a]['accepted'] else 0
            group[a].update(permuted=gain, same=sum(z[4][j] == z[3][ARMS.index(a)] for z in block))
    return out


def contrasts(records, panel, indicator):
    # Run weights are equal. Round to billionths for deterministic sums.
    def value(row, arm):
        data = row[panel]
        if indicator:
            return int(data['structural']['useful'])-int(data[arm]['useful'])
        return round(10**9*(data['structural']['gain']-data[arm]['gain'])/data['n'])
    return np.array([[value(row, a) for a in ARMS[1:]] for row in records], dtype=np.int64)


def summary(records):
    measures = [('main', False), ('main', True), ('wide', False), ('double', False)]
    array = np.hstack([contrasts(records, p, flag) for p, flag in measures])
    n = len(records)
    rng = np.random.default_rng(80415)
    draws = np.vstack([array[rng.integers(n, size=(100, n))].mean(axis=1) for _ in range(200)])
    alpha = 0.025/array.shape[1]
    bounds = np.quantile(draws, [alpha, 1-alpha], axis=0)
    result = dict(runs=n, alpha=alpha, threshold=50)
    for j, (panel, indicator) in enumerate(measures):
        denominator = 1 if indicator else 10**9
        tests = result['useful' if indicator else panel+'_mean'] = {}
        for l, arm in enumerate(ARMS[1:]):
            col = j*(len(ARMS)-1)+l
            tests[arm] = dict(effect=float(array[:, col].mean())/denominator,
                              interval=(bounds[:, col]/denominator).tolist(),
                              wins=int((array[:, col] > 0).sum()), losses=int((array[:, col] < 0).sum()),
                              passed=bool(bounds[0, col] > 0))
    for panel in OUTPUTS:
        rows = [x[panel] for x in records]
        block = result[panel] = dict(n=sum(x['n'] for x in rows), expert=sum(x['expert'] for x in rows))
        for arm in ARMS:
            block[arm] = {m: sum(x[arm][m] for x in rows) for m in rows[0][arm]}
    result['advance'] = (bool((bounds[0] > 0).all())
                         and all(result[p]['structural']['gain'] > 0 for p in OUTPUTS)
                         and all(result['new']['structural']['gain'] > result['new'][a]['gain']
                                 for a in ('fixed', 'combined', 'positional')))
    return result
