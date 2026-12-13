"""Fresh solver tests with whole-run paired uncertainty."""
from random import Random

import numpy as np

from ..scaling.policy import key
from .discovery import ARMS, evaluate, record, rows
from .tools import transfer

N, REPEATS = 1024, 32


def assess(methods, tasks):
    fs = sorted({m['best'] for m in methods.values()} - {0})
    outputs = evaluate(fs, tasks)
    return [[f, record(values), [[j, word, first] for j, (loss, word, first)
                                 in enumerate(values.tolist()) if loss == 0]]
            for f, values in outputs.items()]


def problems(families, seed):
    rng = Random(key(seed, 'transfer'))
    return dict(main=rows(families, REPEATS, key(seed, 'main')),
                transfer=[(6, r, s, rng.getrandbits(64), 512)
                          for r, s in transfer() for _ in range(4)])


def freeze(fit):
    cp = fit['checkpoint']
    return {a: dict(best=m['best'], accepted=m['accepted'],
                    new=m['parent'] is not None and m['parent'] not in cp['initial'],
                    from_blocked=m['parent'] is not None and m['parent'] == cp['victim'],
                    generated=m['slot'] is not None)
            for a, m in fit['methods'].items()}


def export(fit):
    return fit['i'], fit['groups']['main'], freeze(fit)


def test(args):
    (i, families, methods), master = args
    tasks = problems(families, key(master, i))
    return dict(i=i, methods=methods, n={k: len(t) for k, t in tasks.items()},
                outcomes={k: assess(methods, t) for k, t in tasks.items()})


def scores(row):
    result = {}
    for group, data in row['outcomes'].items():
        wins = {f: z['hit'] for f, z, _ in data}
        result[group] = {'expert': wins[0], 'n': row['n'][group]}
        for a, m in row['methods'].items():
            raw = wins[m['best']]
            gain = (raw-wins[0]) if m['accepted'] else 0
            useful = 100*gain >= 2*row['n'][group]
            result[group][a] = dict(**m, raw=raw, gain=gain, useful=useful,
                                    recursive=useful and m['new'], harm=gain < 0)
    return result


def summary(records):
    main = [row['main'] for row in records]
    data = np.asarray([[int(x['growing']['useful'])-int(x[a]['useful'])
                        for a in ARMS[1:]] for x in main], dtype=np.int64)
    rng = np.random.default_rng(80213)
    boot = np.concatenate([data[rng.integers(len(data), size=(200, len(data)))].mean(axis=1)
                           for _ in range(100)])
    bounds = np.quantile(boot, [.005, .995], axis=0)
    comparisons = {a: dict(effect=float(data[:, j].mean()), interval=bounds[:, j].tolist(),
                           wins=int((data[:, j] > 0).sum()), losses=int((data[:, j] < 0).sum()),
                           pass_test=bool(bounds[0, j] > 0))
                   for j, a in enumerate(ARMS[1:])}
    result = dict(n=len(main), comparisons=comparisons,
                  primary_pass=all(c['pass_test'] for c in comparisons.values()))
    for group in records[0]:
        sub = [row[group] for row in records]
        result[group] = dict(expert=sum(x['expert'] for x in sub), trials=sum(x['n'] for x in sub))
        for a in ARMS:
            result[group][a] = {field: sum(x[a][field] for x in sub)
                                for field in sub[0][a] if field != 'best'}
    result['advance'] = (result['primary_pass'] and all(
        result[g]['growing']['gain'] > 0 and result[g]['growing']['recursive'] > 0
        for g in ('main', 'transfer')))
    return result
