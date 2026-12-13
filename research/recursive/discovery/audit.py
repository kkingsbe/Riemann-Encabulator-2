"""Rebuild every outer proposal and transfer edit in pure Python. Recheck proof claims."""
from collections import Counter
import json
import numpy as np
import independent as I
from study import (HERE, C, G, DOMAINS, STATIC, OBJECTIVES, ARMS, BASE, LOCAL, RANDOM,
                   load, report, hashes, canonical, digest, key, partition, policies,
                   require, verify, fresh)
from core import REPS

ROOT=HERE/'results'


def validate_fit(run,seed,count):
    i=run['i']
    fitkey=key(seed,'fit',i)
    split=partition(fitkey)
    require(split==run['split'],'split mismatch')
    require(not set(split['train']+split['adapt']).intersection(split['held']+split['held5']),'leak')
    for obj in OBJECTIVES:
        k=fitkey if obj=='direct' else key(seed,'teaching',i)
        for arm in ARMS:
            pool=[BASE]*4
            age=0
            for j,t in enumerate(run[obj][arm]):
                ed=dict(recursive=pool[0],frozen=BASE,local=LOCAL,random=RANDOM)[arm]
                require(ed==t['editor'] and age==t['age'],'wrong parent')
                ops=I.edits(ed,pool,key(k,'proposal',j),C['proposals'],age)
                programs=pool+ops
                require(programs==t['programs'],'edit differs from independent interpreter')
                order=sorted(range(len(programs)),key=t['scores'].__getitem__)
                new=list(dict.fromkeys(programs[z] for z in order))[:4]
                new+=[new[0]]*(4-len(new))
                require(order[0]==t['winner'] and new==t['pool'],'retention mismatch')
                age=0 if new[0]!=pool[0] else age+C['proposals']
                pool=new
                count['training_edits']+=len(ops)
        require(run[obj]['recursive'][0]==run[obj]['frozen'][0],'starts unequal')


def audit_one(run,rec,count):
    require(run['i']==rec['i'],'wrong test run')
    solvers=policies(run,'direct')
    teachers=policies(run,'teaching')
    teachers['solver_as_editor']=solvers['recursive']
    require(solvers==rec['solvers'] and teachers==rec['teachers'],'code changed')
    for j,c in enumerate(rec['classes']):
        require(set(c['pool'])==set(fresh(key(c['seed'],'pupils'))),'pupil memory')
        require(c['pool'][0]==rec['students']['unedited'][j],'unedited')
        for a,(name,p) in enumerate(teachers.items()):
            moves=I.edits(p,c['pool'],key(c['seed'],'edit'),C['edits'])
            require(moves==c['children'][a],'new solver edits')
            cost=[c['before']]+c['scores'][a*C['edits']:(a+1)*C['edits']]
            sel=([c['pool'][0]]+moves)[cost.index(min(cost))]
            require(sel==c['chosen'][a]==rec['students'][name][j],'selected solver')
            count['transfer_edits']+=len(moves)
    # Recompute the optimum by endpoint indicators, with the opposite color fixed.
    all_nodes=np.arange(32768,dtype=np.uint32)*2+1
    bits=[((all_nodes>>i)&1).astype(np.int16) for i in range(16)]
    for edges,opt in rec['graphs']:
        require(int(np.max(sum(w*abs(bits[a]-bits[b]) for a,b,w in edges)))==opt,'wrong optimum')
        count['graph_optima']+=1
    for d,(dom,rows) in enumerate(zip(DOMAINS,rec['rows'],strict=True)):
        programs=rec['programs']
        require(len(rows)==len(set(map(tuple,rows))),'duplicate episode')
        if dom!='cut':
            allowed=run['split']['held' if dom=='four' else 'held5']
            require(set(REPS[r] for k,r,s,seed,t in rows)==set(allowed),'split drift')
        total=Counter()
        seen=set()
        for u,v,w,first in rec['outcomes'][dom+'_hits']:
            k,r,s,seed,n=rows[v]
            require(4<=first<=n and (u,v) not in seen,'invalid hit')
            seen.add((u,v))
            if k:
                require(I.loss(k,r,s,w)==0,'not an equation')
                verify(k,w<<1,r,s)
            else:
                edges,opt=rec['graphs'][r]
                x=2*w
                require(sum(z for a,b,z in edges if (x>>a&1)!=(x>>b&1))==opt,'bad cut')
            total[programs[u]]+=1
            count[dom+'_certificates']+=1
        for name,p in solvers.items():
            require(total[p]/len(rows)==rec['direct'][name][d],'direct score')
        for name,ps in rec['students'].items():
            require(sum(total[p] for p in ps)/(len(ps)*len(rows))==rec['teaching'][name][d],'teacher score')


if __name__=='__main__':
    fit=load(ROOT/'programs.json.gz')
    test=load(ROOT/'tests.json.gz')
    require(hashes()==fit['files'] and test['fit']==digest(canonical(fit)),'provenance')
    require(test['seed']!=fit['seed'],'seed collision')
    count=Counter()
    for run,rec in zip(fit['runs'],test['records'],strict=True):
        validate_fit(run,fit['seed'],count)
        audit_one(run,rec,count)
    require(report(test['records'])==load(ROOT/'report.json'),'wrong statistics')
    print(json.dumps(dict(count),sort_keys=True))
