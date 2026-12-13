"""Fresh Monte Carlo replication of the selected mechanism on the same finite universe."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from math import comb
from pathlib import Path
from unittest.mock import patch
import numpy as np

import follow
import learn as L
from truth import HERE, REPS
from study import read, dump, hashes

ROOT = HERE/'results'
N = 256
DRAWS = 20000


def train(task):
    index, seed = task
    with patch.dict(L.CONFIG, seed=seed), patch.object(L,'ARMS',('recursive','fixed')):
        # If a warm start has fewer than 16 certified codes, expand the common
        # sample by 1024 codes at a time. G0 is the same in all three arms.
        for cost in range(8192, 31745, 1024):
            with patch.dict(L.CONFIG, warmup=cost):
                try:
                    run=L.fit_one(index)
                    break
                except ValueError as error:
                    if 'warm start' not in str(error):
                        raise
        else:
            raise RuntimeError('warm start failed')
        tx=follow.rerun(run,'no_self')
        _,test=L.split(index)
        banks={'initial':run['start'],'fixed':L.bank_at(run,'fixed',6),'no_self':tx[-1]['bank']}
        for g in range(1,7):
            banks[f'g{g}']=L.bank_at(run,'recursive',g)
        return dict(i=index,cost=cost,fit=L.digest(L.canonical([run,tx])),
                    test=sorted({REPS[r] for r in test}),banks=banks)


def summarize(records):
    names=list(records[0]['scores'])
    scores={a:np.array([r['scores'][a] for r in records]) for a in names}
    indices=np.random.default_rng(36).integers(0,N,size=(DRAWS,N))
    comparisons={}
    for arm in ['no_self','fixed','initial']:
        diff=scores['g6']-scores[arm]
        avg=diff.mean(axis=1)
        # Two prespecified contrasts. Bonferroni 97.5% two-sided intervals.
        ci=np.percentile(avg[indices].mean(axis=1),[1.25,98.75]).tolist()
        comparisons[arm]=dict(pp=float(avg.mean()),width_pp=diff.mean(axis=0).tolist(),
                        ci=ci, wins=int((avg>1e-9).sum()), ties=int((np.abs(avg)<=1e-9).sum()),
                        losses=int((avg< -1e-9).sum()),passed=min(diff.mean(axis=0))>0 and ci[0]>0)
    return dict(n=N,percent={a:float(v.mean()) for a,v in scores.items()},
                extended_warmups=sum(r['cost']!=8192 for r in records),vs=comparisons)


def expected(test,bank,k,masks,prob):
    total=0
    for u in test:
        union=0
        for b in bank:
            union|=masks[b,k].get(u,0)
        total+=prob[k][union.bit_count()]
    return 100*total/len(test)


def main(seed,jobs):
    if len(bytes.fromhex(seed))!=16:
        raise ValueError('128-bit seed required')
    files=hashes()
    for p in ['confirm.py','follow.py','CONFIRM.md']:
        files[p]=L.digest((HERE/p).read_bytes())
    widths=L.CONFIG['widths']
    with ProcessPoolExecutor(jobs) as pool:
        records=list(pool.map(train,[(i,seed) for i in range(N)]))
        print('All banks sealed',L.digest(L.canonical(records)),flush=True)
        used=sorted({f for r in records for bank in r['banks'].values() for f in bank})
        masks={(b,k):d for b,k,d in pool.map(follow.all_cards,
                      [(b,k) for b in used for k in widths],chunksize=3)}
    prob={}
    for k in widths:
        n=4*len(L.shapes(k-3))
        prob[k]=[1-comb(n-m,32)/comb(n,32) for m in range(n+1)]
    for r in records:
        r['scores']={a:[expected(r['test'],bank,k,masks,prob) for k in widths]
                     for a,bank in r['banks'].items()}
    stats=summarize(records)
    print(json.dumps(stats,indent=2))
    return dict(files=files,seed=seed,rows=records,summary=stats)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--record',metavar='HEX_SEED')
    ap.add_argument('--jobs',type=int,default=6)
    args=ap.parse_args()
    path=ROOT/'confirmation.json.gz'
    seed=args.record or json.loads(read(path))['seed']
    data=main(seed,args.jobs)
    if args.record:
        dump(path,data)
        dump(ROOT/'confirmation.json',data['summary'])
    else:
        follow.require(L.canonical(data)==read(path))
        follow.require(L.canonical(data['summary'])==read(ROOT/'confirmation.json'))
        print('PASS. All confirmation histories and expected scores reproduced.')
