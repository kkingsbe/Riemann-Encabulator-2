"""Mechanism experiment on fresh seeds with a common supply of new bytes."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from random import Random
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import gzip
import numpy as np
import rewrite as R
from check_rewrite import edit as byte_edit

ROOT=R.HERE/'supply_run'
ARMS=('recursive','frozen','mutation','copy')
ORIGINAL=R.vary


def matched(bank,start,seed,arm):
    if arm in ('copy','mutation'):
        return ORIGINAL(bank,start,seed,'recursive' if arm=='copy' else 'mutation')
    rng=Random(seed)
    donor=(start if arm=='frozen' else bank[0]).to_bytes(16,'little')
    batch=[]
    for j in range(12):
        parent=rng.choice(bank)
        place,value=rng.randrange(16),rng.randrange(256)
        batch.append(R.apply(parent,donor[2*j],value,j) if j<8 else R.replace(parent,place,value))
    return batch


def check(run,seed):
    k=R.key(seed,'fit',run['i'])
    for a,steps in run['hist'].items():
        for g,step in enumerate(steps):
            active=run['initial'] if a=='frozen' else step['batch'][0]
            rng=Random(R.key(k,g,'proposal'))
            for j,z in enumerate(step['batch'][4:]):
                base=rng.choice(step['batch'][:4])
                slot,value=rng.randrange(16),rng.randrange(256)
                if j>=8 or a=='mutation':
                    expected=byte_edit(base,0,value,omit=-1,where=slot)
                else:
                    pattern=(active>>(16*j))&255
                    literal=(active>>(16*j+8))&255 if a=='copy' else value
                    expected=byte_edit(base,pattern,literal,omit=j)
                R.require(expected==z,'matched supply audit')
    R.require(run['hist']['frozen'][0]==run['hist']['recursive'][0],'unequal start')


def train(arg):
    with patch.object(R,'ARMS',ARMS),patch.object(R,'vary',matched):
        run=R.train(arg)
    check(run,arg[1])
    return run


def report(runs,tests):
    scores={a:100*np.array([t['scores'][a] for t in tests]) for a in ARMS+('initial','unedited')}
    ids=np.random.default_rng(552).integers(0,len(runs),size=(20000,len(runs)))
    result={}
    for a,v in scores.items():
        gap=scores['recursive']-v
        diff=gap[:,:2].mean(axis=1)
        lo,hi=np.percentile(diff[ids].mean(axis=1),[100/120,100-100/120]).tolist()
        stat=dict(mean=float(v[:,:2].mean()),domains=v.mean(axis=0).tolist(),
                  pp=float(diff.mean()),ci=[lo,hi],wins=int((diff>1e-9).sum()),
                  losses=int((diff< -1e-9).sum()),ties=int((abs(diff)<=1e-9).sum()))
        if a in ARMS:
            added=[]
            for r in runs:
                for step in r['hist'][a]:
                    seen=[set(p.to_bytes(16,'little')) for p in step['batch']]
                    added.append(len(set.union(*seen[4:])-set.union(*seen[:4])))
            stat['added']=float(np.mean(added))
            if a!='recursive':
                stat['passed']=bool(lo>0 and min(gap[:,:2].mean(axis=0))>0)
        result[a]=stat
    return result


def run(stage,out,seed,jobs):
    out.mkdir(exist_ok=True,parents=True)
    R.require(len(bytes.fromhex(seed))==16,'seed')
    files={**R.files(),**{s:R.digest((R.HERE/s).read_bytes())
                          for s in ('supply.py','SUPPLY.md','check_rewrite.py')}}
    with ProcessPoolExecutor(jobs) as workers:
        if stage=='fit':
            R.require(not any(out.iterdir()),'directory not empty')
            runs=list(workers.map(train,[(i,seed) for i in range(R.N)]))
            print('sealed',R.dump(out/'fit.json.gz',dict(runs=runs,files=files,seed=seed)),flush=True)
        else:
            archive=R.load(out/'fit.json.gz')
            R.require(archive['seed']!=seed and archive['files']==files,'provenance error')
            runs=archive['runs']
            tests=list(workers.map(R.test,[(r,seed) for r in runs]))
            summary=report(runs,tests)
            R.dump(out/'holdout.json.gz',dict(runs=tests,seed=seed,fit=R.digest(R.canonical(archive))))
            R.dump(out/'summary.json',summary)
            for a,v in summary.items(): print(a,v)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['fit','test','replay'])
    p.add_argument('out',type=Path)
    p.add_argument('--seed')
    p.add_argument('--jobs',type=int,default=7)
    args=p.parse_args()
    if args.mode=='replay':
        with TemporaryDirectory() as tmp:
            for stage,f in [('fit','fit.json.gz'),('test','holdout.json.gz')]:
                run(stage,Path(tmp),R.load(args.out/f)['seed'],args.jobs)
                R.require(gzip.decompress((Path(tmp)/f).read_bytes())==
                          gzip.decompress((args.out/f).read_bytes()),'replay mismatch')
            R.require((Path(tmp)/'summary.json').read_bytes()==(args.out/'summary.json').read_bytes(),'stats')
        print('PASS. Fresh instruction supply study reproduced.')
    elif args.seed:
        run(args.mode,args.out,args.seed,args.jobs)
    else:
        p.error('supply seed')
