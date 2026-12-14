"""Optimistic preflight on the old development population. No new generator."""
from functools import lru_cache
import gzip
import json

import numpy as np

from ..economy.experiment import prepare, organize
from ..economy.native import execute
from ..scaling.policy import key, require
from ..selection.reference import verification
from .development import PREVIOUS, draw, original, row, split, sweeps


def preflight():
    laws, pool = original()
    with gzip.open(PREVIOUS/'results/witnesses.json.gz') as f:
        truth = {(a,b):v for a,b,v,_ in json.load(f)['transfer']}

    @lru_cache(None)
    def wasted(z):
        return verification(row(laws,z), truth[z]) if truth[z] else 0

    grids = []
    for i in range(64):
        base = key('8h preflight', i)
        dev, held = split(key(base,'split'))
        sample = draw(dev, key(base,'examples'), 64)
        offers = [(None,[z]) for z in sample]
        log, stats, _ = execute(*prepare(offers,laws), 'compact', [])
        training = {n: [stats[n-1][0],sum(v<0 for v in log[:n])] for n in (16,24,32,48,64)}
        batches = sweeps(pool,held,key(base,'exposure'),16)
        tasks = sum(batches,[])
        rows, idx = prepare(tasks,laws)
        log, stats, _ = execute(rows,idx,'compact',[])
        logs = organize(log,idx)
        total = 0
        checkpoints = {}
        for j, ((pair,zs), values) in enumerate(zip(tasks,logs,strict=True),1):
            for z,v in zip(zs,values):
                if v < 0:
                    require(truth[z] != 0, 'inconsistent defect')
                    total += wasted(z)
            if j in [len(batches[0])*k for k in (1,4,8,12,16)]:
                checkpoints[j//len(batches[0])] = [stats[j-1][0],total]
        grids.append((training,checkpoints))
    result = dict(runs=len(grids), example_costs={}, sweeps={})
    for n in grids[0][0]:
        samples = [a[n] for a,b in grids]
        result['example_costs'][n] = dict(mean_work=np.mean([x for x,y in samples]),
                                          with_failure=sum(y>0 for x,y in samples))
    for h in grids[0][1]:
        costs = [b[h] for a,b in grids]
        result['sweeps'][h] = dict(mean_work=np.mean([x for x,y in costs]),
                                   avoidable=np.mean([y for x,y in costs]),
                                   free_limit=np.mean([y/x for x,y in costs]),
                                   charged_limits={n:np.mean([(b[h][1]-a[n][0])/b[h][0]
                                                            for a,b in grids]) for n in grids[0][0]})
    return result


if __name__ == '__main__':
    print(json.dumps(preflight(),indent=2))
