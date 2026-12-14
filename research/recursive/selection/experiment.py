"""Group-level selection. One cold sweep and one fresh sweep on the same engine."""
from random import Random

import numpy as np

from ..economy.domain import challenge, lemmas, original, row, samples, split
from ..economy.experiment import prepare
from ..scaling.policy import digest, key, require
from .domain import transfer
from .native import ACTIONS, ARMS, execute, fit

N, FIT, TUNE = 1024, 8, 16
SCALE = dict(held=1, transfer=4)
UNITS, NANOS = 11000, 3600
PRIMARY = ('cold_work', 'cold_time', 'joint_work', 'joint_time')


def train(i, master):
    seed = key(master, i)
    groups = split(key(seed, 'families'))
    ids = [samples(groups[name], key(seed, name), count)
           for name, count in [('fit', FIT), ('tune', TUNE)]]
    x, y = [[row(lemmas(), z) for z in batch] for batch in ids]
    model, ns = fit(x, y)
    # Remove the new alternatives only at the final decision, leaving the
    # training, forecasts and menu untouched. A rebuild must restore all fields.
    restored, _ = fit(x, y)
    require(restored == model, 'restoration')
    return dict(i=i, groups=groups, training=ids[0], tuning=ids[1], model=model,
                restored=digest(restored)), ns


def export(record):
    return record['i'], record['groups']['held'], record['model']


def waves(pool, held, seed):
    return [challenge(pool, held, key(seed, s)) for s in range(2)]


def test(spec, master, bank=None):
    i, held, model = spec
    panels, timing = {}, {}
    for name in (SCALE if bank else ('held',)):
        laws, pool = (lemmas(), original()) if name == 'held' else transfer(*bank)
        seed = key(master, i, name)
        batches = waves(pool, held if name == 'held' else None, seed)
        rows, offsets = prepare(batches[0]+batches[1], laws)
        order = list(ARMS)
        Random(key(seed, 'schedule')).shuffle(order)
        by_arm, times = {}, {}
        for arm in order:
            state = model if arm in ('learned', 'blocked') else [0]*35
            by_arm[arm], times[arm] = execute(rows, offsets, arm, state)
        panels[name] = dict(tasks=digest(batches), arms=by_arm, offers=len(rows))
        timing[name] = times
    return dict(i=i, startup=model[34], panels=panels), timing


def decode(v):
    return v//16384, v%16384-1024


def score(data, ns, startup, fit_ns, scale):
    logs, work, first, last = data
    n = len(logs)//2
    require(len(logs) == len(ns) == len(work) == 2*n and n > 0, 'panel length')
    hit = [decode(log[-1])[1] == 0 for log in logs]
    d = dict(cold_total=sum(hit[:n]), repeat_total=sum(hit[n:]), startup=startup, fit_ns=fit_ns)
    for name, steps, cost, rate in [('work', work, startup, UNITS), ('time', ns, fit_ns, NANOS)]:
        bound = n*scale*rate
        mid = steps[n-1]
        d['cold_'+name] = sum(x and cost+t <= bound for x,t in zip(hit[:n], steps[:n]))
        d['repeat_'+name] = sum(x and t-mid <= bound for x,t in zip(hit[n:], steps[n:]))
        d['joint_'+name] = sum(x and cost+t <= 2*bound for x,t in zip(hit, steps))
        d['first_'+name] = cost+mid
        d['second_'+name] = steps[-1]-mid
    for label, a, b in zip(('verified','instructions','compiled','planning','groups'), first, last, strict=True):
        d['first_'+label], d['second_'+label] = a, b-a
    return d


def scores(record, fit_ns, execution):
    result = {}
    for name, panel in record['panels'].items():
        data = result[name] = dict(offers=panel['offers'], n=len(panel['arms']['direct'][0])//2)
        for arm in ARMS:
            trained = arm in ('learned','blocked')
            data[arm] = score(panel['arms'][arm], execution[name][arm],
                              record['startup'] if trained else 0, fit_ns if trained else 0, SCALE[name])
        require(len({(data[a]['cold_total'], data[a]['repeat_total']) for a in ARMS}) == 1,
                'inconsistent unbounded solves')
    return result


def summary(records):
    n = len(records)
    result = dict(runs=n, units=UNITS, nanoseconds=NANOS)
    for p in SCALE:
        rows = [z[p] for z in records]
        block = result[p] = dict(n=sum(r['n'] for r in rows), offers=sum(r['offers'] for r in rows))
        for a in ARMS:
            block[a] = {k: sum(r[a][k] for r in rows) for k in rows[0][a]}
    cols = [(p, a, m) for p in SCALE for a in ARMS[1:] for m in PRIMARY]
    x = np.array([[round(10**9*(r[p]['learned'][m]-r[p][a][m])/
                         (r[p]['n']*(2 if m.startswith('joint') else 1)))
                   for p, a, m in cols] for r in records], dtype=np.int64)
    rng = np.random.default_rng(80715)
    alpha = result['alpha'] = .025/len(cols)
    draws = np.vstack([x[rng.integers(n, size=(50, n))].mean(axis=1) for _ in range(400)])
    bounds = np.quantile(draws, [alpha, 1-alpha], axis=0)/10**9
    for j, (p, a, m) in enumerate(cols):
        group = result.setdefault(p+'_'+m, {})
        group[a] = dict(effect=float(x[:, j].mean())/10**9, interval=bounds[:, j].tolist(),
                        wins=int(sum(x[:, j] > 0)), losses=int(sum(x[:, j] < 0)),
                        passed=bool(bounds[0, j] > .02))
    result['passed'] = int((bounds[0] > .02).sum())
    result['required'] = len(cols)
    result['advance'] = result['passed'] == len(cols)
    return result
