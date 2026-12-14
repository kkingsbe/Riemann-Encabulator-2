"""Pilot on the prior ten-bit bank. Check the baseline against unchanged 8H."""
import json
from pathlib import Path
import tempfile
import time

import numpy as np

from ..residual.development import sweeps
from ..residual.native import execute as previous
from ..scaling.policy import key, require
from .domain import build, banks, restore
from .experiment import WAVES, PRIMARY, trial, decisions, score
from .native import prepare, library


def pilot():
    library()
    laws,pools = banks()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        start = time.perf_counter_ns()
        receipt = build(path)
        cost = time.perf_counter_ns()-start
        restore(path,receipt)
        rows = []
        for i in range(16):
            spec = 'certificates-pilot'
            block,times = trial(i,spec,(path/'parents.bin',receipt['projection']),('ten',))
            data = block['panels']['ten']
            tasks = sweeps(pools['ten'],None,key(spec,i,'ten'),WAVES)
            raw,_,offsets = prepare(sum(tasks,[]),laws)
            log,stats = previous(raw,offsets,'bounded',[0]*15)
            require(np.array_equal(log,decisions(data)) and
                    stats[-1,0]==data['arms']['direct']['counts'][-1][0],'baseline drift')
            rows.append(score(data,times['ten']))
    result = dict(build_ns=cost,runs=len(rows),bank=receipt)
    for a,c in PRIMARY:
        ratios = np.asarray([[1-r[a][k]/r[c][k] for k in ('work','ns')] for r in rows])
        result[a+'_vs_'+c] = dict(means=ratios.mean(axis=0).tolist(),
                                  sd=ratios.std(axis=0,ddof=1).tolist())
    return result


if __name__ == '__main__':
    print(json.dumps(pilot(),indent=2))
