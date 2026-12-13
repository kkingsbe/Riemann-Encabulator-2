"""Two independent training objectives, a sealed evaluation and deterministic replay."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import numpy as np
from core import (HERE, ARMS, BASE, LOCAL, RANDOM, HYBRID, assemble, canonical, digest,
                  key, fit, generate, evaluate, episodes, partition, graph_suite, verify)

C=json.loads((HERE/'protocol.json').read_text())
G=C['generations']
EXPERT=assemble(11,0,64)  # uniform crossover, a flip and sometimes another
STATIC=dict(initial=BASE,flip=LOCAL,redraw=RANDOM,hybrid=HYBRID,cross=EXPERT)
OBJECTIVES=('direct','teaching')
DOMAINS=('four','five','cut')


def require(x,reason):
    if not x:
        raise ValueError(reason)


def hashes():
    return {p:digest((HERE/p).read_bytes()) for p in ['protocol.json','core.py','machine.cpp',
              'study.py','../codes/truth.py','../codes/scan.c','../codes/learn.py','../codes/protocol.json']}


def dump(path,record):
    data=canonical(record)
    with path.open('xb') as f:
        f.write(gzip.compress(data,compresslevel=5,mtime=0) if path.suffix=='.gz' else data)
    return digest(data)


def load(path):
    content=path.read_bytes()
    return json.loads(gzip.decompress(content) if path.suffix=='.gz' else content)


def rank(cost):
    return list(zip((cost!=0).sum(axis=-1).tolist(),cost.sum(axis=-1).tolist()))


def fresh(k):
    # A compulsory bit flip and 1 to 5 extra live instructions in random order.
    # The mandatory flip has no preferred position.
    rng=Random(k)
    group=[]
    while len(group)<4:
        active=[0]+[rng.randrange(224) for _ in range(rng.randint(1,5))]
        rng.shuffle(active)
        p=assemble(*active)
        if p not in group:
            group.append(p)
    return group


def classroom(editors,families,k,draws):
    """Only the students' code passes through the editor. No teacher as a candidate."""
    rows=episodes(4,families,draws,C['budget4'],key(k,'pupil selection'))
    pool=fresh(key(k,'pupils'))
    old=rank(evaluate(pool,rows)[:,:,0])
    order=sorted(range(4),key=lambda j:old[j])
    pool=[pool[j] for j in order]
    seed=key(k,'edit')
    groups=[generate(p,pool,seed,C['edits'],0) for p in editors]
    flat=[v for b in groups for v in b]
    scores=rank(evaluate(flat,rows)[:,:,0])
    selected=[]
    for i,children in enumerate(groups):
        left=i*C['edits']
        choices=[old[order[0]]]+scores[left:left+C['edits']]
        winner=min(range(len(choices)),key=choices.__getitem__)
        selected.append(([pool[0]]+children)[winner])
    return selected,dict(seed=k,pool=pool,before=old[order[0]],children=groups,
                         scores=scores,chosen=selected)


def teach(index,seed,split):
    k=key(seed,'teaching',index)
    pools={a:[BASE]*4 for a in ARMS}
    ages={a:0 for a in ARMS}
    history={a:[] for a in ARMS}
    for g in range(G):
        for arm,pool in pools.items():
            editor=dict(recursive=pool[0],frozen=BASE,local=LOCAL,random=RANDOM)[arm]
            candidates=generate(editor,pool,key(k,'proposal',g),C['proposals'],ages[arm])
            programs=pool+candidates
            total=[[0,0] for p in programs]
            proofs=[]
            for j in range(C['pupils_fit']):
                _,log=classroom(programs,split['train'],key(k,g,j),C['fit_per_family'])
                proofs.append(digest(canonical(log)))
                for i in range(len(programs)):
                    v=i*C['edits']
                    winner=min([log['before']]+log['scores'][v:v+C['edits']])
                    for q in range(2):
                        total[i][q]+=winner[q]
            order=sorted(range(len(programs)),key=total.__getitem__)
            top=list(dict.fromkeys(programs[j] for j in order))[:4]
            new=top+[top[0]]*(4-len(top))
            history[arm].append(dict(editor=editor,age=ages[arm],programs=programs,scores=total,
                                     winner=order[0],pool=new,distinct=len(set(candidates)),proofs=proofs))
            ages[arm]=0 if new[0]!=pool[0] else ages[arm]+C['proposals']
            pools[arm]=new
    require(history['recursive'][0]==history['frozen'][0],'teacher start')
    return history


def fit_one(args):
    i,seed=args
    solver=fit(i,seed,C)
    history=teach(i,seed,solver['split'])
    return dict(i=i,split=solver['split'],direct=solver['history'],teaching=history)


def policies(run,objective):
    out=STATIC.copy()
    for arm,steps in run[objective].items():
        out[arm]=steps[-1]['pool'][0]
        if arm=='recursive':
            for g,v in enumerate(steps[:-1],1):
                out[f'g{g}']=v['pool'][0]
    return out


def test_one(args):
    run,seed=args
    i=run['i']
    k=key(seed,'assessment',i)
    split=run['split']
    tested=episodes(4,split['held'],C['test_per_family'],C['budget4'],key(k,4))
    wider=episodes(5,split['held5'],C['test_per_family'],C['budget5'],key(k,5))
    graph,oracle,edges=graph_suite(key(k,'graphs'),C['graphs'],C['budget4'])
    groups=[tested,wider,graph]
    direct=policies(run,'direct')
    teachers=policies(run,'teaching')
    teachers['solver_as_editor']=direct['recursive']
    pupils={'unedited':[]}
    pupils.update({a:[] for a in teachers})
    classrooms=[]
    for j in range(C['pupils_test']):
        children,log=classroom(list(teachers.values()),split['adapt'],key(k,'school',j),C['adapt_per_family'])
        pupils['unedited'].append(log['pool'][0])
        for name,child in zip(teachers,children,strict=True):
            pupils[name].append(child)
        classrooms.append(log)
    # Keep one trajectory per distinct program on the common test tape.
    programs=sorted(set(direct.values())|{p for pp in pupils.values() for p in pp})
    outcomes={}
    counts={}
    for domain,rows in zip(DOMAINS,groups,strict=True):
        block=evaluate(programs,rows,oracle)
        for j,(width,r,s,_,limit) in enumerate(rows):
            for loss,w,first in block[:,j,:].tolist():
                require((loss==0)==(0<first<=limit),'first hit')
                if loss==0:
                    if width:
                        verify(width,w<<1,r,s)
                    else:
                        graph_edges,opt=edges[r]
                        require(sum(t for a,b,t in graph_edges if (((w<<1)>>a)^((w<<1)>>b))&1)==opt,
                                'wrong cut')
        outcomes[domain]=digest(block.astype('<u8').tobytes())
        counts[domain]={p:int((t[:,0]==0).sum()) for p,t in zip(programs,block)}
        # All certified solutions, keyed by episode and program index.
        outcomes[domain+'_hits']=[[int(u),int(v),int(block[u,v,1]),int(block[u,v,2])]
                                  for u,v in zip(*np.where(block[:,:,0]==0))]
    def performance(mapping):
        return {name:[sum(counts[d][p] for p in ps)/(len(ps)*len(rows))
                      for d,rows in zip(DOMAINS,groups,strict=True)] for name,ps in mapping.items()}
    return dict(i=i,programs=programs,rows=groups,graphs=edges,teachers=teachers,
                solvers=direct,classes=classrooms,students=pupils,outcomes=outcomes,
                direct=performance({a:[p] for a,p in direct.items()}),teaching=performance(pupils))


def report(records):
    n=len(records)
    require([x['i'] for x in records]==list(range(C['runs'])),'incomplete set')
    ids=np.random.default_rng(505).integers(0,n,size=(C['bootstrap'],n))
    result={}
    for obj in OBJECTIVES:
        vals={a:100*np.array([r[obj][a] for r in records]) for a in sorted(records[0][obj])}
        means={a:dict(score=float(v[:,:2].mean()),domains=v.mean(axis=0).tolist()) for a,v in vals.items()}
        diff={}
        for a,v in vals.items():
            gap=vals['recursive']-v
            d=gap[:,:2].mean(axis=1)
            ci=np.percentile(d[ids].mean(axis=1),[0.625,99.375]).tolist()
            diff[a]=dict(pp=float(d.mean()),ci=ci,widths=gap[:,:2].mean(axis=0).tolist(),
                         graph=float(gap[:,2].mean()),wins=int((d>1e-9).sum()),losses=int((d< -1e-9).sum()),
                         ties=int((abs(d)<=1e-9).sum()))
        criteria={a:ci['ci'][0]>0 and min(ci['widths'])>0 for a,ci in diff.items() if a in ('initial','frozen')}
        result[obj]=dict(means=means,contrasts=diff,criteria=criteria,passed=all(criteria.values()))
    return result


def batch(stage,out,jobs,seed):
    out.mkdir(parents=True,exist_ok=True)
    if len(bytes.fromhex(seed))!=16:
        raise ValueError('expected 128-bit hex seed')
    path=out/'programs.json.gz'
    with ProcessPoolExecutor(jobs) as workers:
        if stage=='fit':
            if any(out.iterdir()):
                raise ValueError('expected empty directory')
            runs=list(workers.map(fit_one,[(i,seed) for i in range(C['runs'])]))
            print('Sealed',dump(path,dict(seed=seed,files=hashes(),runs=runs)),flush=True)
        else:
            archive=load(path)
            require(seed!=archive['seed'] and hashes()==archive['files'],'seed reuse or source drift')
            records=list(workers.map(test_one,[(run,seed) for run in archive['runs']]))
            result=report(records)
            print('Tested',dump(out/'tests.json.gz',dict(seed=seed,fit=digest(canonical(archive)),
                                                         records=records)),flush=True)
            with (out/'report.json').open('x') as dest:
                dest.write(json.dumps(result,indent=2,sort_keys=True)+'\n')
            for obj,section in result.items():
                print(obj,section['criteria'])
                for a,v in section['means'].items():
                    print(a,round(v['score'],3),[round(x,3) for x in v['domains']])
                for a in ['initial','frozen','local','random']:
                    print(a,section['contrasts'][a])


def replay(out,jobs):
    with TemporaryDirectory() as tmp:
        for stage,file in [('fit','programs.json.gz'),('test','tests.json.gz')]:
            batch(stage,Path(tmp),jobs,load(out/file)['seed'])
            require(gzip.decompress((Path(tmp)/file).read_bytes())==gzip.decompress((out/file).read_bytes()),
                    'replay mismatch in '+file)
        require((out/'report.json').read_bytes()==(Path(tmp)/'report.json').read_bytes(),'summary drift')
    print('PASS. Rebuilt every trajectory digest, certified answer, and summary.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=['fit','test','replay'])
    p.add_argument('out',type=Path)
    p.add_argument('--jobs',type=int,default=7)
    p.add_argument('--seed')
    a=p.parse_args()
    if a.stage=='replay':
        replay(a.out,a.jobs)
    elif not a.seed:
        p.error('supply a fresh 128-bit hex seed')
    else:
        batch(a.stage,a.out,a.jobs,a.seed)
