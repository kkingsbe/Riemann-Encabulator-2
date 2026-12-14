"""Fit on disjoint families and replay fixed-budget prefixes of complete searches."""
from random import Random

import numpy as np

from ..routing.catalogue import lemmas
from ..scaling.policy import digest, key, require
from .domain import challenge, original, row, samples, split, transfer
from .native import ARMS, array, execute, fit

FIT, TUNE = 8, 8


def train(i, master):
    seed = key(master, i)
    groups = split(key(seed, 'families'))
    fit_ids, tune_ids = [samples(groups[name], key(seed, name), count)
                         for name, count in [('fit', FIT), ('tune', TUNE)]]
    x, y = [[row(lemmas(), z) for z in ids] for ids in (fit_ids, tune_ids)]
    model, times = fit(x, y)
    # The zero-length slate entry comes from rebuilding without a rule.
    # Restore the learned candidates, tune again and require exact agreement.
    restored, _ = fit(x, y)
    require(restored == model, 'restoration')
    return dict(i=i, groups=groups, training=fit_ids, tuning=tune_ids,
                model=model, restored=digest(restored)), times


def export(record):
    m = record['model']
    return record['i'], record['groups']['held'], m['selected'], {k: m[k] for k in ('learned', 'blocked')}


def prepare(tasks, laws):
    rows, offsets = [], [0]
    for _, recipes in tasks:
        rows.extend(row(laws, z) for z in recipes)
        offsets.append(len(rows))
    return array(rows), offsets


def organize(log, offsets):
    # Each row ends at the first successful verification or list exhaustion.
    result = []
    for a, b in zip(offsets, offsets[1:]):
        values = log[a:b]
        if -1024 in values:
            values = values[:values.index(-1024)]
        result.append(values)
    return result


def test(spec, master, bank=None):
    i, held, program, costs = spec
    panels, timing = {}, {}
    for name in (('held', 'transfer') if bank else ('held',)):
        laws, pool = (lemmas(), original()) if name == 'held' else transfer(*bank)
        seed = key(master, i, name)
        tasks = challenge(pool, held if name == 'held' else None, seed)
        rows, offsets = prepare(tasks, laws)
        order = list(ARMS)
        Random(key(seed, 'schedule')).shuffle(order)
        by_arm, times = {}, {}
        for arm in order:
            log, counters, clocks = execute(rows, offsets, arm, program)
            by_arm[arm] = [organize(log, offsets), counters]
            times[arm] = clocks
        panels[name] = dict(tasks=digest(tasks), arms=by_arm, offers=len(rows))
        timing[name] = times
    return dict(i=i, costs=costs, panels=panels), timing


def score(data, cap, startup):
    logs, counters = data
    total = three = cold = warm = screened = visits = 0
    for log, metrics in zip(logs, counters, strict=True):
        solved = log[-1] == 0
        total += solved
        three += solved and sum(v <= 0 for v in log) <= 3
        screened += sum(v > 0 for v in log)
        visits += len(log)
        cold += solved and metrics[0]+startup <= cap
        warm += solved and metrics[0] <= cap
    work, checked, tests, stored, entries = counters[-1]
    return dict(total=total, three=three, cold=cold, warm=warm, screened=screened, visited=visits,
                work=work, startup=startup, checks=checked, probes=tests, payload=stored, entries=entries)


def timed(logs, timestamps, cap, startup):
    return sum(z[-1] == 0 and t+startup <= cap for z, t in zip(logs, timestamps, strict=True))


N = 1024
SCALE = dict(held=1, transfer=8)
UNITS, NANOS = 11000, 3600


def scores(test_record, fit_times, execution):
    result = {}
    for name, panel in test_record['panels'].items():
        data = result[name] = dict(offers=panel['offers'])
        for arm in ARMS:
            logs, counters = panel['arms'][arm]
            n = data['n'] = len(logs)
            scale = SCALE[name]*n
            startup = test_record['costs'].get(arm, 0)
            record = data[arm] = score([logs, counters], scale*UNITS, startup)
            ns = execution[name][arm]
            record['elapsed'] = timed(logs, ns, scale*NANOS, fit_times.get(arm, 0))
            record['ns'] = ns[-1]
            record['fit_ns'] = fit_times.get(arm, 0)
            record['charged'] = record['work']+startup
            record['useful'] = 0
        for arm in ARMS:
            data[arm]['useful'] = int(50*(data[arm]['cold']-data['direct']['cold']) >= n)
    return result


def summary(records):
    result = dict(runs=len(records), units=UNITS, nanoseconds=NANOS)
    for panel in SCALE:
        rows = [z[panel] for z in records]
        block = result[panel] = dict(n=sum(r['n'] for r in rows), offers=sum(r['offers'] for r in rows))
        for arm in ARMS:
            totals = {k: sum(r[arm][k] for r in rows) for k in rows[0][arm]}
            totals['mean'] = {k: float(np.mean([r[arm][k]/r['n'] for r in rows]))
                              for k in ('cold', 'warm', 'three', 'elapsed')}
            totals['peak_payload'] = max(r[arm]['payload'] for r in rows)
            block[arm] = totals
    columns = [(p, a, m) for p in SCALE for a in ARMS[1:] for m in ('cold', 'elapsed')]
    x = np.array([[round(10**9*(r[p]['learned'][m]-r[p][a][m])/r[p]['n'])
                   for p, a, m in columns] for r in records], dtype=np.int64)
    n = len(x)
    rng = np.random.default_rng(80615)
    alpha = result['alpha'] = .025/len(columns)
    draws = np.vstack([x[rng.integers(n, size=(100, n))].mean(axis=1) for _ in range(200)])
    bounds = np.quantile(draws, [alpha, 1-alpha], axis=0)/10**9
    for j, (p, a, m) in enumerate(columns):
        group = result.setdefault(p+'_'+m, {})
        group[a] = dict(effect=float(x[:, j].mean())/10**9, interval=bounds[:, j].tolist(),
                        wins=int(sum(x[:, j] > 0)), losses=int(sum(x[:, j] < 0)),
                        passed=bool(bounds[0, j] > .02))
    result['advance'] = bool((bounds[0] > .02).all())
    return result
