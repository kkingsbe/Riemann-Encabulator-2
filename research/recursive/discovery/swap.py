"""Post-score diagnostic. Swap the two halves of the learned editor on identical trials."""
from concurrent.futures import ProcessPoolExecutor
import json
from random import Random
import numpy as np
import rewrite as R

ROOT=R.HERE/'rewrite_run'
SPLIT=sum(255<<(8*j) for j in range(0,16,2))


def combine(matcher,replacement):
    return (matcher&SPLIT)|(replacement&~SPLIT)


def probe(args):
    run,test=args
    seed=run['initial']
    rec=run['hist']['recursive'][-1]['bank'][0]
    mut=run['hist']['mutation'][-1]['bank'][0]
    edits=dict(initial=seed,recursive=rec,mutation=mut,
               replace_only=combine(seed,rec),match_only=combine(rec,seed),
               m_replace_only=combine(seed,mut),m_match_only=combine(mut,seed))
    groups=[R.pupils(list(edits.values()),list(edits),run['split']['adapt'],item['seed'],
                     R.C['adapt_per_family']) for item in test['trials']]
    ps={name:[g['chosen'][i] for g in groups] for i,name in enumerate(edits)}
    for name in ('recursive','mutation','initial'):
        R.require(ps[name]==test['students'][name],'baseline mismatch')
    programs=sorted({p for v in ps.values() for p in v})
    scores={a:[] for a in ps}
    for rows in test['tasks'][:2]:
        block=R.evaluate(programs,rows)
        for u,v in zip(*np.where(block[:,:,0]==0)):
            k,r,s,_,_=rows[v]
            R.verify(k,int(block[u,v,1])<<1,r,s)
        totals={p:int((block[j,:,0]==0).sum()) for j,p in enumerate(programs)}
        for name,group in ps.items():
            scores[name].append(sum(totals[p] for p in group)/(len(rows)*len(group)))
    for name in ('recursive','mutation','initial'):
        R.require(scores[name]==test['scores'][name][:2],'test mismatch')
    # A replacement not present in any incumbent is a new proposal token.
    novel={}
    for name,hist in run['hist'].items():
        novel[name]=[]
        for step in hist:
            tokens=[set(p.to_bytes(16,'little')) for p in step['batch']]
            novel[name].append(len(set.union(*tokens[4:])-set.union(*tokens[:4])))
    return dict(i=run['i'],novel=novel,students=ps,scores=scores)


def main(jobs):
    fit=R.load(ROOT/'fit.json.gz')
    trial=R.load(ROOT/'holdout.json.gz')
    with ProcessPoolExecutor(jobs) as pool:
        rows=list(pool.map(probe,zip(fit['runs'],trial['runs'],strict=True)))
    scores={a:np.asarray([r['scores'][a] for r in rows]).mean(axis=1)*100 for a in rows[0]['scores']}
    resample=np.random.default_rng(5001).integers(0,len(rows),size=(20000,len(rows)))
    contrasts={}
    for a,b in [('recursive','replace_only'),('recursive','match_only'),('replace_only','initial'),
                ('match_only','initial'),('mutation','m_replace_only'),('mutation','m_match_only')]:
        d=scores[a]-scores[b]
        contrasts[a+' minus '+b]=dict(pp=float(d.mean()),
                      ci95=np.percentile(d[resample].mean(axis=1),[2.5,97.5]).tolist())
    novel={a:float(np.mean([r['novel'][a] for r in rows])) for a in R.ARMS}
    summary=dict(means={a:float(d.mean()) for a,d in scores.items()},comparisons=contrasts,
                 new_byte_values_per_batch=novel)
    print(json.dumps(summary,indent=2))
    return dict(summary=summary,runs=rows)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs',type=int,default=6)
    parser.add_argument('--record',action='store_true')
    args=parser.parse_args()
    result=main(args.jobs)
    if args.record:
        R.dump(ROOT/'swaps.json.gz',result)
    else:
        R.require(R.canonical(R.load(ROOT/'swaps.json.gz'))==R.canonical(result),'diagnostic drift')
        print('PASS. Match and replacement ablations reproduced.')
