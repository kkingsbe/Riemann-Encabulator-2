"""Experiment 6B. Competing choices of training edits, fixed reward and learner."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse
import gzip
import json
from tempfile import TemporaryDirectory
from unittest.mock import patch
import experiment as A
import editor as E
import numpy as np

ARMS = ('focused','coverage','static','passive','exploit')
PAIRS = [('focused','passive'),('focused','coverage'),('focused','static'),
         ('focused','exploit'),('coverage','passive'),('coverage','static')]


def precision_inverse(memory):
    p = memory.gram/E.TRIES + np.eye(E.DIM)*E.PENALTY
    return np.linalg.inv(p)


def design(x, inverse, weights=None):
    """Two random anchors then greedy log determinant gains on centered features.

    All candidates are available to coverage and static. Focused uses the 31
    highest predicted candidates after excluding the anchors. No labels of the
    current group are available. The kernel is only 64 by 64.
    """
    avail = np.arange(2,E.SLATE)
    if weights is not None:
        est = x[2:] @ np.array(weights,dtype=np.int64)
        avail = np.argsort(-est,kind='stable')[:len(avail)//2] + 2
        avail.sort()
    kernel = (x @ inverse) @ x.T
    order = [0]
    while len(order)<E.TRIES:
        n = len(order)
        # Center at the running mean, including the uncertainty of that mean.
        v = kernel[order].mean(axis=0)
        variances = np.diag(kernel) - 2*v + v[order].mean()
        if n==1:
            pick = 1
        else:
            pick = int(avail[np.argmax(np.rint(variances[avail]*1e10))])
            avail = avail[avail!=pick]
        # Sherman-Morrison correction for the newly added centered observation.
        q = kernel[:,pick]-v
        kernel -= np.outer(q,q)/((n+1)/n+variances[pick])
        order.append(pick)
    return order


def train(args):
    i, seed = args
    root = E.key('information',seed,i)
    split = E.partition(root)
    banks = {a:E.Memory() for a in ARMS}
    fixed = precision_inverse(E.Memory())
    hist = []
    for g in range(E.GENERATIONS):
        logs = []
        cov = {a:precision_inverse(banks[a]) for a in ('focused','coverage')}
        ws = {a:banks[a].weights() for a in ('focused','exploit')}
        for t in range(E.GROUPS):
            kid = E.key(root,'practice',g,t)
            rows, parent, deck, x, log = E.prepare(split['train'],2,kid)
            first = list(range(E.TRIES))
            picks = dict.fromkeys(ARMS, first)
            if g:
                picks = dict(focused=design(x,cov['focused'],ws['focused']),
                             coverage=design(x,cov['coverage']), static=design(x,fixed),
                             passive=first, exploit=E.choose(x,ws['exploit'],True))
            costs = E.assess(rows,parent,deck,picks)
            for a,indices in picks.items():
                banks[a].add(x[indices],[costs[j] for j in indices])
            log.update(picks=picks, costs=[[k,*c] for k,c in costs.items()])
            logs.append(log)
        weights = {a:m.weights() for a,m in banks.items()}
        hist.append(dict(weights=weights,logs=logs))
    E.require(len(set(tuple(w) for w in hist[0]['weights'].values()))==1,'common start')
    return dict(i=i,split=split,history=hist)


def snapshots(run):
    out = {'random':[0]*E.DIM}
    for j in (1,2,4,8):
        for a,w in run['history'][j-1]['weights'].items():
            out[a+str(j)] = w
    return out


def test(args):
    # Scope the alternate snapshot list to the current worker. The exact
    # Study 6A calibration, retention, tests and verifier remain unchanged.
    with patch.object(E,'snapshots',snapshots):
        return E.test(args)


def report(records):
    E.require([r['i'] for r in records]==list(range(E.RUNS)), 'missing run')
    values = {a:100*np.array([r['scores'][a] for r in records]) for a in sorted(records[0]['scores'])}
    E.require(all(np.array_equal(values[a+'1'],values['passive1']) for a in ARMS), 'unequal starts')
    means = {k:dict(mean=float(v[:,:2].mean()), domains=v.mean(axis=0).tolist())
             for k,v in values.items()}
    ids = np.random.default_rng(607).integers(0,E.RUNS,size=(20000,E.RUNS))
    tail = 2.5/len(PAIRS)
    tests = {}
    for a,b in PAIRS:
        gap = values[a+'8']-values[b+'8']
        d = gap[:,:2].mean(axis=1)
        lo,hi = np.percentile(d[ids].mean(axis=1),[tail,100-tail]).tolist()
        domains = gap.mean(axis=0).tolist()
        tests[a+'_'+b] = dict(pp=float(d.mean()),ci=[lo,hi],domains=domains,
                                wins=int((d>1e-9).sum()),ties=int((abs(d)<=1e-9).sum()),
                                losses=int((d< -1e-9).sum()),passed=lo>0 and min(domains[:2])>0)
    criteria = {a:all(tests[k]['passed'] for k in tests if k.startswith(a+'_'))
                for a in ('focused','coverage')}
    return dict(runs=E.RUNS,level=100-2*tail,means=means,contrasts=tests,criteria=criteria)


def files():
    return {**A.files(), **{p:E.digest((E.HERE/p).read_bytes()) for p in ('information.py','INFORMATION.md')}}


def stage(mode,out,jobs,seed):
    E.require(bytes.fromhex(seed).hex()==seed and len(seed)==32,'128-bit lowercase seed required')
    out.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(jobs) as workers:
        if mode=='fit':
            E.require(not any(out.iterdir()),'expected empty directory')
            runs = list(workers.map(train, [(i,seed) for i in range(E.RUNS)]))
            print('fit',E.dump(out/'fit.json.gz',dict(seed=seed,files=files(),runs=runs)),flush=True)
        else:
            fit = E.load(out/'fit.json.gz')
            E.require(fit['files']==files() and seed!=fit['seed'],'drift or seed reuse')
            E.require(not (out/'holdout.json.gz').exists(),'test already recorded')
            data = list(workers.map(test, [(r,seed) for r in fit['runs']]))
            scores = report(data)
            print('test',E.dump(out/'holdout.json.gz', dict(seed=seed,fit=E.digest(E.canonical(fit)),runs=data)))
            (out/'summary.json').write_text(json.dumps(scores,indent=2,sort_keys=True)+'\n')
            for name,d in scores['means'].items():
                print(name,round(d['mean'],4),np.round(d['domains'],4).tolist())
            for name,d in scores['contrasts'].items():
                print(name,d)
            print(scores['criteria'],flush=True)


def replay(out,jobs):
    with TemporaryDirectory() as tmp:
        for mode,path in [('fit','fit.json.gz'),('test','holdout.json.gz')]:
            stage(mode,Path(tmp),jobs,E.load(out/path)['seed'])
            E.require(gzip.decompress((Path(tmp)/path).read_bytes())==
                      gzip.decompress((out/path).read_bytes()),'replay drift '+path)
        E.require((Path(tmp)/'summary.json').read_bytes()==(out/'summary.json').read_bytes(),
                  'summary differs')
    print('PASS. Reproduced all training choices, selected programs, witnesses and estimates.')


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
