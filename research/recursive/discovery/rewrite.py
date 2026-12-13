"""Post-Study-5 extension. Executable match/replace rules edit VM code and editors."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import gzip
import json
import numpy as np
from study import (C, G, HERE, BASE, DOMAINS, dump, load, key, canonical, digest, hashes,
                   fresh, episodes, graph_suite, evaluate, generate, partition, rank, verify,
                   require)

ARMS=('recursive','frozen','mutation')
SLOTS=8
N=C['runs']


def files():
    return {**hashes(),**{p:digest((HERE/p).read_bytes()) for p in ('rewrite.py','FOLLOWUP.md')}}


def replace(code,where,value):
    return (code & ~(255<<(8*where))) | (value<<(8*where))


def apply(code,pattern,value,omit=None):
    candidates=(i for i in range(8 if omit is None else 16) if omit is None or i//2!=omit)
    index=min(candidates,key=lambda i:(((code>>(8*i))&255)^pattern).bit_count())
    return replace(code,index,value)


def vary(bank,initial,seed,arm):
    rng=Random(seed)
    donor=(initial if arm=='frozen' else bank[0]).to_bytes(16,'little')
    out=[]
    for j in range(C['proposals']):
        parent=rng.choice(bank)
        slot,value=rng.randrange(16),rng.randrange(256)
        if j>=8 or arm=='mutation':
            out.append(replace(parent,slot,value))
        else:
            out.append(apply(parent,donor[2*j],donor[2*j+1],j))
    return out


def actions(editor,target,mode,k,pool):
    if mode=='bit':
        return generate(BASE,pool,k,8,0)
    code=editor.to_bytes(16,'little')
    slots=Random(k)
    children=[]
    for j in range(8):
        a=code[2*j]
        b=code[(2*j+(3 if mode=='rotate' else 1))%16]
        if mode=='place':
            children.append(replace(target,slots.randrange(8),b))
        elif mode=='unedited':
            children.append(target)
        else:
            children.append(apply(target,a,b))
    return children


def pupils(editors,types,families,seed,repeats):
    tasks=episodes(4,families,repeats,C['budget4'],key(seed,'feedback'))
    pool=fresh(key(seed,'start'))
    costs=rank(evaluate(pool,tasks)[:,:,0])
    pool=[pool[j] for j in sorted(range(4),key=costs.__getitem__)]
    before=min(costs)
    batch=[]
    for e,mode in zip(editors,types,strict=True):
        batch.extend(actions(e,pool[0],mode,key(seed,'place'),pool))
    losses=rank(evaluate(batch,tasks)[:,:,0])
    selected=[]
    scores=[]
    for i in range(0,len(batch),8):
        options=[before]+losses[i:i+8]
        j=options.index(min(options))
        selected.append(([pool[0]]+batch[i:i+8])[j])
        scores.append(options[j])
    return dict(pool=pool,seed=seed,chosen=selected,before=before,scores=scores,
                trial_hash=digest(canonical([batch,losses])))


def train(args):
    i,seed=args
    k=key(seed,'fit',i)
    split=partition(k)
    initial=Random(key(k,'initial')).getrandbits(128)
    hist={arm:[] for arm in ARMS}
    for arm in ARMS:
        bank=[initial]*4
        for g in range(G):
            batch=bank+vary(bank,initial,key(k,g,'proposal'),arm)
            logs=[pupils(batch,['edit']*len(batch),split['train'],key(k,g,t),2)
                  for t in range(C['pupils_fit'])]
            scores=np.sum([l['scores'] for l in logs],axis=0).tolist()
            indices=sorted(range(len(batch)),key=scores.__getitem__)
            bank=list(dict.fromkeys(batch[j] for j in indices))[:4]
            bank+=[bank[0]]*(4-len(bank))
            hist[arm].append(dict(batch=batch,bank=bank,scores=scores,trace=digest(canonical(logs))))
    require(hist['recursive'][0]==hist['frozen'][0],'unequal start')
    return dict(i=i,split=split,initial=initial,hist=hist)


def test(args):
    run,seed=args
    k=key(seed,'test',run['i'])
    d=run['split']
    edits={a:t[-1]['bank'][0] for a,t in run['hist'].items()}
    edits['initial']=run['initial']
    for j in range(G-1):
        edits[f'g{j+1}']=run['hist']['recursive'][j]['bank'][0]
    for mode in ['rotate','place','unedited','bit']:
        edits[mode]=edits['recursive']
    labels=list(edits)
    trials=[pupils(list(edits.values()),labels,d['adapt'],key(k,j),C['adapt_per_family'])
            for j in range(C['pupils_test'])]
    students={a:[t['chosen'][i] for t in trials] for i,a in enumerate(labels)}
    programs=sorted({p for s in students.values() for p in s})
    graph,oracle,edges=graph_suite(key(k,'graphs'),C['graphs'],C['budget4'])
    tasks=[episodes(4,d['held'],C['test_per_family'],C['budget4'],key(k,4)),
           episodes(5,d['held5'],C['test_per_family'],C['budget5'],key(k,5)),graph]
    scores={a:[] for a in students}
    proofs=[]
    for rows in tasks:
        block=evaluate(programs,rows,oracle)
        counts={p:int((v[:,0]==0).sum()) for p,v in zip(programs,block)}
        wins=[]
        for u,v in zip(*np.where(block[:,:,0]==0)):
            w=int(block[u,v,1])
            width,r,s,_,_=rows[v]
            if width:
                verify(width,w<<1,r,s)
            else:
                es,opt=edges[r]
                require(sum(t for a,b,t in es if (((w<<1)>>a)^((w<<1)>>b))&1)==opt,'cut')
            wins.append([int(u),int(v),w])
        proofs.append(dict(digest=digest(block.astype('<u8').tobytes()),wins=wins))
        for a,ps in students.items():
            scores[a].append(sum(counts[p] for p in ps)/(len(ps)*len(rows)))
    return dict(i=run['i'],students=students,programs=programs,trials=trials,
                scores=scores,tasks=tasks,graphs=edges,proofs=proofs)


def summary(records):
    require([r['i'] for r in records]==list(range(N)),'incomplete')
    ids=np.random.default_rng(551).integers(0,N,size=(C['bootstrap'],N))
    vals={a:100*np.array([r['scores'][a] for r in records]) for a in sorted(records[0]['scores'])}
    out={}
    for a,v in vals.items():
        delta=vals['recursive']-v
        d=delta[:,:2].mean(axis=1)
        ci=np.percentile(d[ids].mean(axis=1),[0.625,99.375]).tolist()
        out[a]=dict(score=float(v[:,:2].mean()),domains=v.mean(axis=0).tolist(),
                    pp=float(d.mean()),ci=ci,wins=int((d>1e-9).sum()),ties=int((abs(d)<=1e-9).sum()),
                    losses=int((d< -1e-9).sum()))
    criteria={a:out[a]['ci'][0]>0 and float(min((vals['recursive']-vals[a])[:,:2].mean(axis=0)))>0
              for a in ['initial','frozen','mutation','place']}
    return dict(criteria=criteria,arms=out)


def run(stage,out,seed,jobs):
    out.mkdir(exist_ok=True,parents=True)
    require(len(bytes.fromhex(seed))==16,'expected 128-bit seed')
    with ProcessPoolExecutor(jobs) as pool:
        if stage=='fit':
            require(not any(out.iterdir()),'use an empty directory')
            runs=list(pool.map(train,[(i,seed) for i in range(N)]))
            print('sealed',dump(out/'fit.json.gz',dict(seed=seed,files=files(),runs=runs)),flush=True)
        else:
            archive=load(out/'fit.json.gz')
            require(archive['files']==files() and archive['seed']!=seed,'hashes or seed')
            rr=list(pool.map(test,[(r,seed) for r in archive['runs']]))
            result=summary(rr)
            print('tested',dump(out/'holdout.json.gz',dict(seed=seed,fit=digest(canonical(archive)),runs=rr)))
            dump(out/'summary.json',result)
            print(result['criteria'])
            for a,v in result['arms'].items():
                print(a,v)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=['fit','test','replay'])
    p.add_argument('out',type=Path)
    p.add_argument('--jobs',type=int,default=7)
    p.add_argument('--seed')
    args=p.parse_args()
    if args.stage=='replay':
        with TemporaryDirectory() as tmp:
            for stage,f in [('fit','fit.json.gz'),('test','holdout.json.gz')]:
                run(stage,Path(tmp),load(args.out/f)['seed'],args.jobs)
                require(gzip.decompress((Path(tmp)/f).read_bytes())==
                        gzip.decompress((args.out/f).read_bytes()),'replay drift')
            require((Path(tmp)/'summary.json').read_bytes()==(args.out/'summary.json').read_bytes(),'statistics')
        print('PASS. All instruction-level training and transfer results reproduced.')
    elif args.seed:
        run(args.stage,args.out,args.seed,args.jobs)
    else:
        p.error('supply a seed')
