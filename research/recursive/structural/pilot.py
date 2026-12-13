"""Separate deterministic pilot namespaces, whole source-family splits."""
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np

from .experiment import PANELS, export, scores, test
from .policy import ARMS, train


def pilot(i):
    fit = train((i, '8d pilot fit'))
    return scores(test((export(fit), '8d pilot test')))


if __name__ == '__main__':
    with ProcessPoolExecutor(6) as pool:
        records = list(pool.map(pilot, range(48)))
    result = {}
    for p in PANELS:
        rows = [x[p] for x in records]
        panel = result[p] = dict(n=sum(x['n'] for x in rows), expert=sum(x['expert'] for x in rows))
        for a in ARMS:
            gains = np.array([x[a]['gain']/x['n'] for x in rows])
            diff = [(x['structural']['gain']-x[a]['gain'])/x['n'] for x in rows]
            panel[a] = dict(mean=float(gains.mean()), spread=float(np.std(diff, ddof=1)),
                            paired=float(np.mean(diff)), two=sum(x[a]['two'] for x in rows),
                            quartiles=np.quantile(gains, [.25, .5, .75]).tolist())
    print(json.dumps(result, sort_keys=True, indent=2))
