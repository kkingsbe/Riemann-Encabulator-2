"""Development pilot excludes every reserved family. No transfer calls."""
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np

from .experiment import export, scores, test
from .policy import ARMS, train


def run(i):
    trained = train((i, '8e pilot fit'))
    return scores(test((export(trained), '8e pilot menus'), pilot=True))['held']


if __name__ == '__main__':
    with ProcessPoolExecutor(4) as pool:
        records = list(pool.map(run, range(64)))
    report = dict(runs=len(records), n=sum(z['n'] for z in records))
    for name in (*ARMS, 'extra'):
        diff = [(z['learned']-z[name])/z['n'] for z in records]
        rates = [z[name]/z['n'] for z in records]
        report[name] = dict(mean=float(np.mean(rates)), delta=float(np.mean(diff)),
                            sd=float(np.std(diff, ddof=1)), wins=sum(x > 0 for x in diff),
                            quartiles=np.quantile(diff, [.25, .5, .75]).tolist())
    print(json.dumps(report, sort_keys=True, indent=2))
