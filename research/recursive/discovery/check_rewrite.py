"""Reconstruct the instruction-level editor from byte strings rather than integer masks."""
import json
from random import Random
from collections import Counter
import numpy as np

import independent
from rewrite import HERE, ARMS, C, G, BASE, load, canonical, digest, require, key, files, summary
from core import REPS, verify, partition

ROOT=HERE/'rewrite_run'


def edit(x,a,b,omit=None,where=None):
    arr=bytearray(x.to_bytes(8 if omit is None else 16,'little'))
    if where is None:
        distance=[(sum(c!=d for c,d in zip(format(v,'08b'),format(a,'08b'))),j)
                  for j,v in enumerate(arr) if j//2!=omit]
        where=min(distance)[1]
    arr[where]=b
    return int.from_bytes(arr,'little')


def train(run,seed):
    k=key(seed,'fit',run['i'])
    require(run['split']==partition(k),'family drift')
    start=Random(key(k,'initial')).getrandbits(128)
    require(run['initial']==start,'changed start')
    for arm in ARMS:
        bank=[start]*4
        for g,log in enumerate(run['hist'][arm]):
            rng=Random(key(k,g,'proposal'))
            donor=(start if arm=='frozen' else bank[0]).to_bytes(16,'little')
            candidates=bank.copy()
            for j in range(12):
                parent=rng.choice(bank)
                pos,value=rng.randrange(16),rng.randrange(256)
                new=(edit(parent,donor[2*j],donor[2*j+1],omit=j) if j<8 and arm!='mutation'
                     else edit(parent,0,value,omit=-1,where=pos))
                candidates.append(new)
            require(candidates==log['batch'],'proposal mismatch')
            order=sorted(range(16),key=lambda u:log['scores'][u])
            bank=list(dict.fromkeys(candidates[z] for z in order))[:4]
            bank+=[bank[0]]*(4-len(bank))
            require(bank==log['bank'],'selection error')


def check(run,record,count):
    require(run['i']==record['i'],'run mismatch')
    teachers={a:run['hist'][a][-1]['bank'][0] for a in sorted(run['hist'])}
    teachers['initial']=run['initial']
    for i in range(G-1):
        teachers[f'g{i+1}']=run['hist']['recursive'][i]['bank'][0]
    for mode in ['rotate','place','unedited','bit']:
        teachers[mode]=teachers['recursive']
    for j,item in enumerate(record['trials']):
        seed=key(item['seed'],'place')
        best=item['pool'][0]
        for index,(mode,p) in enumerate(teachers.items()):
            b=p.to_bytes(16,'little')
            rng=Random(seed)
            if mode=='bit':
                candidates=independent.edits(BASE,item['pool'],seed,8)
            elif mode=='unedited':
                candidates=[best]*8
            else:
                candidates=[edit(best,b[2*i],b[(2*i+(3 if mode=='rotate' else 1))%16],
                              where=rng.randrange(8) if mode=='place' else None) for i in range(8)]
            chosen=record['students'][mode][j]
            require(chosen in [best]+candidates and chosen==item['chosen'][index],'invalid pupil')
            count['selected_programs']+=1
    for d,(rows,proof) in enumerate(zip(record['tasks'],record['proofs'],strict=True)):
        counts=Counter()
        seen=set()
        for u,v,w in proof['wins']:
            k,r,s,seed,limit=rows[v]
            require((u,v) not in seen,'duplicate')
            seen.add((u,v))
            if k:
                require(REPS[r] in run['split']['held' if k==4 else 'held5'],'source overlap')
                require(independent.loss(k,r,s,w)==0,'wrong equation')
                verify(k,w<<1,r,s)
                count['verified_recodings']+=1
            else:
                edges,opt=record['graphs'][r]
                require(sum(t for a,b,t in edges if ((w<<1)>>a&1)!=((w<<1)>>b&1))==opt,'bad cut')
                count['optimal_cuts']+=1
            counts[record['programs'][u]]+=1
        for a,ps in record['students'].items():
            require(sum(counts[p] for p in ps)/(len(ps)*len(rows))==record['scores'][a][d],
                    'changing score')
    # Evaluate cuts again with a different orientation of the bipartition.
    bits=[((np.arange(32768,dtype=np.uint32)*2+1)>>j&1).astype(np.int16) for j in range(16)]
    for edges,opt in record['graphs']:
        require(int(np.max(sum(w*abs(bits[a]-bits[b]) for a,b,w in edges)))==opt,'max-cut optimum')
        count['graph_optima']+=1


if __name__=='__main__':
    fit=load(ROOT/'fit.json.gz')
    trial=load(ROOT/'holdout.json.gz')
    require(fit['files']==files() and trial['fit']==digest(canonical(fit)),'hash drift')
    count=Counter()
    for run,record in zip(fit['runs'],trial['runs'],strict=True):
        train(run,fit['seed'])
        check(run,record,count)
    require(summary(trial['runs'])==load(ROOT/'summary.json'),'statistical drift')
    print(json.dumps(dict(count),sort_keys=True))
