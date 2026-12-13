"""Study 6C. Independent replication with a frozen policy and a matched shortlist."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import information as B
from information import E, np, design, precision_inverse

N = 1024
ARMS = (*B.ARMS,'frozen','blind')
TESTS = ('passive','exploit','static','coverage','frozen','blind','early')


def train(args):
    i, seed = args
    root = E.key('replication',seed,i)
    split = E.partition(root)
    mem = {a:E.Memory() for a in ARMS}
    fixed = precision_inverse(E.Memory())
    history, snapshots = [], {}
    frozen = None
    empty = [0]*E.DIM
    for g in range(E.GENERATIONS):
        logs = []
        cov = {a:precision_inverse(mem[a]) for a in ('focused','coverage','frozen','blind')}
        w = {a:mem[a].weights() for a in ('focused','exploit')}
        for t in range(E.GROUPS):
            kid = E.key(root,'practice',g,t)
            rows, parent, deck, x, log = E.prepare(split['train'],2,kid)
            first = list(range(E.TRIES))
            picks = dict.fromkeys(ARMS, first)
            if g:
                picks = dict(focused=design(x,cov['focused'],w['focused']),
                             coverage=design(x,cov['coverage']),static=design(x,fixed),
                             passive=first,exploit=E.choose(x,w['exploit'],True),
                             frozen=design(x,cov['frozen'],frozen),
                             blind=design(x,cov['blind'],empty))
            costs = E.assess(rows,parent,deck,picks)
            for a,indices in picks.items():
                E.require(len(indices)==len(set(indices))==8 and indices[:2]==[0,1],
                          'selection budget')
                mem[a].add(x[indices],[costs[j] for j in indices])
            log.update(picks=picks,costs=[[k,*c] for k,c in costs.items()])
            logs.append(log)
        weights = {a:m.weights() for a,m in mem.items()}
        if g==0:
            frozen = weights['focused']
            E.require(all(weights[a]==frozen for a in ARMS),'unequal initial history')
        if g+1 in (1,2,4):
            snapshots['g'+str(g+1)] = weights['focused']
        if g+1==E.GENERATIONS:
            snapshots.update(weights)
        history.append(E.digest(E.canonical([weights,logs])))
    return dict(i=i,split=split,history=history,snapshots=snapshots)


def snapshots(run):
    return dict(random=[0]*E.DIM, **run['snapshots'])


def test(args):
    with patch.object(E,'snapshots',snapshots):
        t = E.test(args)
    # Keep the actual selected code and calibration summary and bind all
    # candidate indices and labels to a digest for deterministic full replay.
    for c in t['classrooms']:
        c['trace'] = E.digest(E.canonical([c.pop('picks'),c.pop('costs')]))
    return t


def report(records):
    E.require([r['i'] for r in records]==list(range(N)), 'missing run')
    values = {a:100*np.array([r['scores'][a] for r in records]) for a in sorted(records[0]['scores'])}
    means = {k:dict(mean=float(v[:,:2].mean()), domains=v.mean(axis=0).tolist())
             for k,v in values.items()}
    ids = np.random.default_rng(608).integers(0,N,size=(20000,N),dtype=np.int32)
    tail = 2.5/len(TESTS)
    tests = {}
    for a in TESTS:
        rhs = (values['g1']+values['g2'])/2 if a=='early' else values[a]
        gap = values['focused']-rhs
        d = gap[:,:2].mean(axis=1)
        lo,hi = np.percentile(d[ids].mean(axis=1),[tail,100-tail]).tolist()
        domains = gap.mean(axis=0).tolist()
        tests[a] = dict(pp=float(d.mean()),ci=[lo,hi],domains=domains,
                        wins=int((d>1e-9).sum()),ties=int((abs(d)<=1e-9).sum()),
                        losses=int((d< -1e-9).sum()),passed=lo>0 and min(domains[:2])>0)
    return dict(runs=N,level=100-2*tail,means=means,contrasts=tests,
                passed=all(t['passed'] for t in tests.values()))


def files():
    return {**B.files(),**{p:E.digest((E.HERE/p).read_bytes()) for p in ('confirm.py','CONFIRM.md')}}


def stage(mode,out,jobs,seed):
    E.require(bytes.fromhex(seed).hex()==seed and len(seed)==32,'128-bit lowercase seed')
    out.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(jobs) as workers:
        if mode=='fit':
            E.require(not any(out.iterdir()),'expected empty directory')
            work = workers.map(train, [(i,seed) for i in range(N)])
        else:
            fit = E.load(out/'fit.json.gz')
            E.require(fit['files']==files() and seed!=fit['seed'],'drift or seed reuse')
            E.require(not (out/'holdout.json.gz').exists(),'test already recorded')
            work = workers.map(test, [(r,seed) for r in fit['runs']])
        records = []
        for row in work:
            records.append(row)
            if len(records)%128==0:
                print(mode,len(records),flush=True)
    if mode=='fit':
        print('fit',E.dump(out/'fit.json.gz',dict(seed=seed,files=files(),runs=records)),flush=True)
    else:
        scores = report(records)
        print('test',E.dump(out/'holdout.json.gz', dict(seed=seed,fit=E.digest(E.canonical(fit)),runs=records)))
        (out/'summary.json').write_text(json.dumps(scores,indent=2,sort_keys=True)+'\n')
        for name,d in scores['means'].items():
            print(name,round(d['mean'],4),np.round(d['domains'],4).tolist())
        for name,d in scores['contrasts'].items():
            print(name,d)
        print('all seven',scores['passed'],flush=True)


def replay(out,jobs):
    with TemporaryDirectory() as tmp:
        for mode,path in [('fit','fit.json.gz'),('test','holdout.json.gz')]:
            stage(mode,Path(tmp),jobs,E.load(out/path)['seed'])
            E.require(gzip.decompress((Path(tmp)/path).read_bytes())==
                      gzip.decompress((out/path).read_bytes()),'replay drift '+path)
        E.require((Path(tmp)/'summary.json').read_bytes()==(out/'summary.json').read_bytes(),
                  'summary differs')
    print('PASS. Reproduced all training digests, selected programs, witnesses and estimates.')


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
