"""Sealed assessment. Only one checked candidate at a time can affect a ranking."""
from functools import lru_cache
import numpy as np

from ..codes.truth import REPS
from ..routing.policy import bank, episodes, pairs
from ..scaling.policy import key
from .policy import ARMS, run_tool
from .proposals import hit

N, REPEATS = 1024, 4
PANELS = ('main', 'wide', 'new', 'aligned')


@lru_cache(None)
def extra():
    return {REPS[r] for r, _ in bank()[7]} - {REPS[r] for r, _ in bank()[6]}


def export(fit):
    frozen = [[fit['methods'][a][field] for field in ('spec', 'accepted')] for a in ARMS]
    return fit['i'], fit['groups']['held'], frozen


def test(args):
    (i, held, frozen), master = args
    panels = {}
    for k in (6, 7):
        tasks = pairs(k, set(held) | (extra() if k == 7 else set()))
        raw = episodes(k, tasks, key(master, i, k), REPEATS)
        block = []
        for j, p in enumerate(tasks):
            methods = [[run_tool(k, p, a, spec, aligned) for a, (spec, _) in zip(ARMS, frozen)]
                       for aligned in ([False, True] if k == 7 else [False])]
            block.append([*p, raw[REPEATS*j:REPEATS*(j+1)], *methods])
        panels[str(k)] = block
    return dict(i=i, deployed=[z[1] for z in frozen], panels=panels)


def scores(row):
    out = {}
    six = set(bank()[6])
    for panel in PANELS:
        block = row['panels']['6' if panel == 'main' else '7']
        if panel == 'new':
            block = [z for z in block if tuple(z[:2]) not in six]
        pos = 4 if panel == 'aligned' else 3
        n = len(block)*REPEATS
        base = sum(x[0] == 0 for z in block for x in z[2])
        group = out[panel] = dict(n=n, expert=base)
        for j, a in enumerate(ARMS):
            raw = sum(hit(x, z[pos][j]) for z in block for x in z[2])
            accepted = row['deployed'][j]
            gain = raw-base if accepted else 0
            group[a] = dict(raw=raw, gain=gain, accepted=accepted, harm=gain < 0,
                            two=100*gain >= 2*n, useful=2*gain >= n, sixty=5*gain >= 3*n,
                            first=sum(z[pos][j][0][0][1] == 0 for z in block),
                            proved=sum(bool(z[pos][j][1]) for z in block))
    return out



def contrasts(records, panel, indicator):
    # Run weights are equal. Round to billionths for deterministic sums.
    def value(row, arm):
        data = row[panel]
        if indicator:
            return int(data['adaptive']['useful'])-int(data[arm]['useful'])
        return round(10**9*(data['adaptive']['gain']-data[arm]['gain'])/data['n'])
    return np.array([[value(row, a) for a in ARMS[1:]] for row in records], dtype=np.int64)


def summary(records):
    measures = [('main', False), ('main', True), ('wide', False)]
    array = np.hstack([contrasts(records, p, flag) for p, flag in measures])
    n = len(records)
    rng = np.random.default_rng(80315)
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
    for panel in PANELS:
        rows = [x[panel] for x in records]
        block = result[panel] = dict(n=sum(x['n'] for x in rows), expert=sum(x['expert'] for x in rows))
        for arm in ARMS:
            block[arm] = {m: sum(x[arm][m] for x in rows) for m in rows[0][arm]}
    result['advance'] = (bool((bounds[0] > 0).all())
                         and all(result[p]['adaptive']['gain'] > 0 for p in ('main', 'wide', 'new'))
                         and all(result['new']['adaptive']['gain'] > result['new'][a]['gain']
                                 for a in ('fixed', 'combined')))
    return result
