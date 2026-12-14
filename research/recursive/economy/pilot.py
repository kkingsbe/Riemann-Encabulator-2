"""Only width-eight development. No transfer generation in the pilot."""
import json
import numpy as np

from .experiment import ARMS, export, score, test, train


def pilot():
    rows, singletons, disagreements = [], 0, 0
    for i in range(64):
        fit, build = train(i, 'pilot 8f derive')
        record, times = test(export(fit), 'pilot 8f application')
        arms = record['panels']['held']['arms']
        n = len(arms['learned'][0])
        block = {}
        for arm in ARMS:
            z = score(arms[arm], n*11000, record['costs'].get(arm, 0))
            block[arm] = [z['work']/n, z['startup']/n, z['screened'], z['three']/n, z['cold']/n,
                          (times['held'][arm][-1]+build.get(arm, 0))/n]
        disagreements += sum(any(x>0 for x in a) != any(x>0 for x in b)
                             for a, b in zip(arms['learned'][0], arms['compact'][0]))
        singletons += len(fit['model']['selected']) == 1
        rows.append(block)
    result = dict(runs=len(rows), singleton=singletons, disagreements=disagreements)
    for arm in ARMS:
        data = np.array([z[arm] for z in rows])
        delta = np.array([z['learned'][4]-z[arm][4] for z in rows])
        result[arm] = dict(means=data.mean(axis=0).tolist(), sd=float(delta.std(ddof=1)),
                           direct_quartiles=np.quantile(data[:, 0], [.25, .5, .75]).tolist())
    return result


if __name__ == '__main__':
    print(json.dumps(pilot(), sort_keys=True, indent=2))
