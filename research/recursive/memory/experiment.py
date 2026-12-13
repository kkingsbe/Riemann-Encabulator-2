"""Study 6 CLI. Fit before generating a separate evaluation seed."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ['OPENBLAS_NUM_THREADS'] = '1'
import numpy as np
from editor import (HERE, RUNS, GENERATIONS, train, test, canonical, digest, dump, load,
                    require, hashes)

COMPARISONS = ('random','shuffled','recent','passive8','code','heuristic','late_early')


def files():
    upstream = {'../discovery/'+p:h for p,h in hashes().items()}
    return {**upstream,**{p:digest((HERE/p).read_bytes())
                          for p in ('experiment.py','editor.py','protocol.md')}}


def report(records):
    require([r['i'] for r in records]==list(range(RUNS)), 'missing run')
    values = {a:100*np.array([r['scores'][a] for r in records]) for a in sorted(records[0]['scores'])}
    require(np.array_equal(values['active1'],values['passive1']), 'unequal starts')
    means = {k:dict(mean=float(v[:,:2].mean()), domains=v.mean(axis=0).tolist())
             for k,v in values.items()}
    gaps = {tag:values['active8']-values[tag] for tag in COMPARISONS[:-1]}
    gaps['late_early'] = (values['active8']+values['active7']-values['active2']-values['active1'])/2
    ids = np.random.default_rng(606).integers(0, RUNS, size=(20000,RUNS))
    tail = 2.5/len(COMPARISONS)
    tests = {}
    for a, gap in gaps.items():
        d = gap[:,:2].mean(axis=1)
        lo,hi = np.percentile(d[ids].mean(axis=1),[tail,100-tail]).tolist()
        domains = gap.mean(axis=0).tolist()
        tests[a] = dict(pp=float(d.mean()), ci=[lo,hi], domains=domains,
                        wins=int((d>1e-9).sum()),ties=int((abs(d)<=1e-9).sum()),
                        losses=int((d< -1e-9).sum()), passed=lo>0 and min(domains[:2])>0)
    memory = all(tests[k]['passed'] for k in ('random','shuffled','recent'))
    progressive = memory and tests['late_early']['passed']
    feedback = progressive and tests['passive8']['passed']
    criteria = dict(memory=memory, progressive=progressive, feedback=feedback,
                    context=tests['code']['passed'], heuristic=tests['heuristic']['passed'])
    return dict(runs=RUNS, level=100-2*tail, means=means, contrasts=tests, criteria=criteria)


def stage(mode, out, jobs, seed):
    require(bytes.fromhex(seed).hex()==seed and len(seed)==32, 'need a lowercase 128-bit hex seed')
    out.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(jobs) as workers:
        if mode=='fit':
            require(not any(out.iterdir()),'expected empty directory')
            runs = list(workers.map(train, [(i,seed) for i in range(RUNS)]))
            print('fit',dump(out/'fit.json.gz',dict(seed=seed, files=files(), runs=runs)),flush=True)
        else:
            fit = load(out/'fit.json.gz')
            require(fit['files']==files() and seed!=fit['seed'], 'drift or seed reuse')
            require(not (out/'holdout.json.gz').exists(), 'test already recorded')
            data = list(workers.map(test, [(r,seed) for r in fit['runs']]))
            scores = report(data)
            print('test',dump(out/'holdout.json.gz', dict(seed=seed, fit=digest(canonical(fit)), runs=data)))
            (out/'summary.json').write_text(json.dumps(scores,indent=2,sort_keys=True)+'\n')
            for name,d in scores['means'].items():
                print(name,round(d['mean'],4),np.round(d['domains'],4).tolist())
            for name,d in scores['contrasts'].items():
                print(name,d)
            print(scores['criteria'],flush=True)


def replay(out,jobs):
    with TemporaryDirectory() as tmp:
        for mode,path in [('fit','fit.json.gz'),('test','holdout.json.gz')]:
            stage(mode,Path(tmp),jobs,load(out/path)['seed'])
            require(gzip.decompress((Path(tmp)/path).read_bytes())==
                    gzip.decompress((out/path).read_bytes()),'replay drift '+path)
        require((Path(tmp)/'summary.json').read_bytes()==(out/'summary.json').read_bytes(),
                'summary differs')
    print('PASS. Reproduced training histories, all selected code, test witnesses and summary.')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['fit','test','replay'])
    p.add_argument('out',type=Path)
    p.add_argument('--jobs',type=int,default=7)
    p.add_argument('--seed')
    args = p.parse_args()
    if args.mode=='replay':
        replay(args.out,args.jobs)
    elif not args.seed:
        p.error('supply --seed')
    else:
        stage(args.mode,args.out,args.jobs,args.seed)
