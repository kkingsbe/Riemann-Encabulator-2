"""Exposure to development lists. No access to new transfer data."""
import json
import time
import numpy as np

from ..economy.experiment import prepare
from ..scaling.policy import key, require
from ..selection.reference import verification
from .development import draw, original, row, split, sweeps
from .native import ARMS, TRAINED, execute, fit, library
from .ledger import feed


def pilot(reuse=False, count=8):
    library()
    laws,pool = original()
    trials = []
    start = time.perf_counter()
    for i in range(64):
        seed = key('8H development pilot',i)
        dev,held = split(key(seed,'split'))
        examples = draw(dev,key(seed,'examples'),32)
        rec, ns = fit(*feed(i,dev)) if reuse else fit([row(laws,z) for z in examples])
        model = rec['model']
        batches = sweeps(pool,held,key(seed,'exposure'),count)
        tasks = sum(batches,[])
        m = len(batches[0])
        rows, idx = prepare(tasks,laws)
        offsets = np.asarray(idx,dtype=np.int32)
        r = dict(n=m, rules=model[1])
        for a in ARMS:
            log,s = execute(rows,offsets,a,model)
            charge = np.array([model[14],ns]) if a in TRAINED else np.zeros(2)
            r[a] = np.r_[s[m-1,[0,5]]+charge, s[-1,[0,5]]+charge, s[-1,3]]
            if a == 'compact':
                wasted = sum(verification(tuple(map(int,rows[j])),int(log[j])-16384)
                             for j in np.flatnonzero(log>=16384))
                r['perfect'] = int(s[-1,0])-wasted+model[14]
            if a == 'complete':
                require(not np.any(log>=16384), 'incomplete path check')
        trials.append(r)
    z = dict(runs=len(trials), nonempty=sum(r['rules']>0 for r in trials),
             seconds=time.perf_counter()-start)
    for a in ARMS:
        x = np.array([r[a] for r in trials])
        ratios = np.array([1-r['learned'][2:4]/r[a][2:4] for r in trials])
        z[a] = dict(mean=x.mean(axis=0).tolist(), savings=ratios.mean(axis=0).tolist(),
                    sd=ratios.std(axis=0,ddof=1).tolist(),
                    optimistic_limit=np.mean([1-r['perfect']/r[a][2] for r in trials]))
    return z


if __name__ == '__main__':
    import sys
    print(json.dumps(pilot('--reuse' in sys.argv, 12 if '--long' in sys.argv else 8),indent=2))
