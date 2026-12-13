"""Development only. Estimate paired variability and check the six-bit floor."""
from concurrent.futures import ProcessPoolExecutor
import json
import time

import numpy as np

from .bank import banks, episodes, verify
from .native import evaluate
from .policy import deploy, key, train

BUDGETS = (96, 256, 512)


def pilot(i):
    t = time.process_time()
    fit = train((i, 'development-v1'))
    train_time = time.process_time()-t
    k = key('pilot7-assessment', i)
    chosen = [deploy(fit['weights'], fit['split']['adapt'], key(k, j), strong)['selected']
              for strong in [False, True] for j in range(12)]
    programs = sorted({p for c in chosen for p in c.values()})
    ids = [[programs.index(c[a]) for c in chosen] for a in ('focused', 'coverage', 'expert')]
    tapes = episodes(banks()[0], fit['split']['held'], 8, key(k,'matched'))
    rates = []
    for n in BUDGETS:
        for width in (4, 5, 6):
            rows = [(width, *p, n) for p in tapes]
            block = evaluate(programs, rows)
            for u, v in zip(*np.where(block[:, :, 0] == 0)):
                verify(width, int(block[u, v, 1])*2, *rows[v][1:3])
            rates.append((block[:, :, 0] == 0).mean(axis=1)[ids].mean(axis=1).tolist())
    return rates, train_time, time.process_time()-t


if __name__ == '__main__':
    t = time.perf_counter()
    with ProcessPoolExecutor(6) as pool:
        rows = list(pool.map(pilot, range(32)))
    values = np.array([row[0] for row in rows]).reshape(-1,3,3,3)*100
    gaps = values[:, :, :, 0]-values[:, :, :, 1]
    print(json.dumps(dict(runs=len(rows), budgets=BUDGETS, widths=[4,5,6],
                          expert_pct=values[:, :, :, 2].mean(axis=0).tolist(),
                          pooled_pct=values[:, :, :, :2].mean(axis=(0,3)).tolist(),
                          six_sd_pp=gaps[:,:,2].std(axis=0, ddof=1).tolist(),
                          interaction_sd_pp=(gaps[:,:,2]-gaps[:,:,0]).std(axis=0, ddof=1).tolist(),
                          mean_train_cpu=np.mean([r[1] for r in rows]),
                          mean_total_cpu=np.mean([r[2] for r in rows]),
                          wall=time.perf_counter()-t),indent=2))
