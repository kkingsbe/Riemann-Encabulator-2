"""Export only the frozen methods. Width-eight assessment sees no training examples."""
import numpy as np

from ..scaling.policy import key, require
from .domain import WIDTH, check, menu, tasks
from .policy import ARMS, play

N = 1024
PRIMARY = ('held', 'transfer')
DIAGNOSTICS = ('main', 'wide', 'double')
PANELS = PRIMARY+DIAGNOSTICS


def export(fit):
    return (fit['i'], fit['groups']['held'], fit['model']['weights'],
            [fit['methods'][a]['spec'] for a in ARMS])


def test(args, pilot=False):
    (i, held, weights, specs), master = args
    weights = np.asarray(weights, dtype=np.int64)
    panels = {}
    for panel in (('held',) if pilot else PANELS):
        block = []
        for p in tasks(panel, held):
            tape = key(master, i, panel, p) if panel in PRIMARY else 0
            cache = {}
            tools = [play(panel, p, spec, weights, cache, tape) for spec in specs]
            # A separate fourth check for the unfiltered search measures headroom.
            v = specs[ARMS.index('static')][0]
            j = cache[v][3]
            value, proof = check(WIDTH[panel], p, menu(panel, p, v, tape)[j])
            require(not tools[-1][1] or tools[0][1], 'certified deferral lost a same-list solve')
            block.append([*p, tools, [j, value, proof]])
        panels[panel] = block
    return dict(i=i, panels=panels)


def scores(row):
    result = {}
    for panel, block in row['panels'].items():
        values = {arm: sum(bool(z[2][j][1]) for z in block) for j, arm in enumerate(ARMS)}
        values['n'] = len(block)
        values['extra'] = sum(bool(z[2][1][1] or z[3][2]) for z in block)
        result[panel] = values
    return result


def summary(records):
    """Paired runs, shared bootstrap indices and simultaneous two-sided intervals."""
    result = dict(runs=len(records), threshold=5)
    for panel in PANELS:
        rows = [z[panel] for z in records]
        block = result[panel] = dict(n=sum(r['n'] for r in rows))
        for a in (*ARMS, 'extra'):
            block[a] = dict(hits=sum(r[a] for r in rows),
                            useful=sum(20*(r[a]-r['static']) >= r['n'] for r in rows),
                            harm=sum(r[a] < r['static'] for r in rows),
                            mean=float(np.mean([r[a]/r['n'] for r in rows])))
    columns = [(p, a, useful) for p in PRIMARY for a in ARMS[1:] for useful in (False, True)]

    def value(run, p, a, indicator):
        z = run[p]
        if indicator:
            return int(20*(z['learned']-z['static']) >= z['n']) - int(20*(z[a]-z['static']) >= z['n'])
        return round(10**9*(z['learned']-z[a])/z['n'])

    x = np.array([[value(r, *col) for col in columns] for r in records], dtype=np.int64)
    alpha = result['alpha'] = .025/len(columns)
    rng = np.random.default_rng(80515)
    n = len(x)
    draws = np.vstack([x[rng.integers(n, size=(100, n))].mean(axis=1) for _ in range(200)])
    bounds = np.quantile(draws, [alpha, 1-alpha], axis=0)
    for j, (p, a, useful) in enumerate(columns):
        block = result.setdefault(p+('_useful' if useful else '_mean'), {})
        denom = 1 if useful else 10**9
        margin = .05 if a == 'static' and not useful else 0.
        interval = (bounds[:, j]/denom).tolist()
        block[a] = dict(effect=float(x[:, j].mean())/denom, interval=interval,
                        wins=int((x[:, j] > 0).sum()), losses=int((x[:, j] < 0).sum()),
                        margin=margin, passed=interval[0] > margin)
    passes = {a: all(result[p+m][a]['passed'] for p in PRIMARY for m in ('_mean', '_useful'))
              for a in ARMS[1:]}
    result['advance'] = all(passes.values())
    result['compact'] = all(passes[a] for a in passes if a != 'union')
    return result
