"""Check the replication using the scalar verifier and recomputed denominators."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import confirm as C
from confirm import E
from independent import solve


def inspect(args):
    i,train_seed,test_seed,fit,t = args
    E.require(i==t['i']==fit['i'],'index')
    split = E.partition(E.key('replication',train_seed,i))
    E.require(split==fit['split'] and not set(split['held']+split['held5']).intersection(
              split['train']+split['adapt']),'family overlap')
    E.require(len(fit['history'])==8 and all(len(v)==64 for v in fit['history']),'fit hash')
    root = E.key('examination',test_seed,i)
    graph,oracle,edges = E.graph_suite(E.key(root,'graphs'),16,96)
    rows = [E.episodes(4,split['held'],8,96,E.key(root,4)),
            E.episodes(5,split['held5'],8,256,E.key(root,5)),graph]
    E.require(E.canonical([rows,edges])==E.canonical([t['rows'],t['graphs']]),'test reconstruction')
    names = set(C.ARMS)|{'g1','g2','g4','random','heuristic','cross','unedited'}
    E.require(set(t['scores'])==names and len(t['classrooms'])==12,'test arms')
    for j,log in enumerate(t['classrooms']):
        kid = E.key(root,'fresh',j)
        E.require(log['seed']==kid and log['pool']==E.fresh(E.key(kid,'pupils')),'population')
        start = min(range(4),key=log['baseline'].__getitem__)
        parent = log['pool'][start]
        E.require(start==log['start'] and log['selected']['unedited']==parent,'parent')
        E.require(log['selected']['cross']==E.EXPERT and set(log['selected'])==names,'arms')
        for a,p in log['selected'].items():
            if a!='cross':
                E.require(sum(b!=0 for b in (p^parent).to_bytes(8,'little'))<=1,'edit budget')
    programs = t['programs']
    E.require(sorted({p for l in t['classrooms'] for p in l['selected'].values()})==programs,'code')
    counts = Counter()
    for d,block in enumerate(rows):
        counts['tests']+=len(programs)*len(block)
        hits = {}
        totals = Counter()
        for u,v,word,first in t['wins'][d]:
            E.require(0<=u<len(programs) and 0<=v<len(block) and (u,v) not in hits,'bad location')
            width,r,s,_,limit = block[v]
            E.require(4<=first<=limit and word>=0,'bad witness')
            if width:
                E.verify(width,word*2,r,s)
            else:
                E.require(word<32768 and oracle[r,word]==0,'max cut')
            hits[u,v] = (word,first)
            totals[programs[u]]+=1
            counts[width]+=1
        for a in names:
            amount = sum(totals[l['selected'][a]] for l in t['classrooms'])
            E.require(t['scores'][a][d]==amount/(12*len(block)),'score')
        u,v = i%len(programs),i%len(block)
        cost,w,first = solve(programs[u],block[v],edges)
        E.require(hits.get((u,v))==((w,first) if cost==0 else None),'scalar replay')
    return counts


def main(jobs):
    root = E.HERE/'replication'
    fit = E.load(root/'fit.json.gz')
    test = E.load(root/'holdout.json.gz')
    E.require(C.files()==fit['files'] and E.digest(E.canonical(fit))==test['fit'],'provenance')
    E.require(fit['seed']!=test['seed'] and len(fit['runs'])==len(test['runs'])==C.N,'size')
    counts = Counter()
    with ProcessPoolExecutor(jobs) as workers:
        for row in workers.map(inspect,((i,fit['seed'],test['seed'],r,t)
                for i,(r,t) in enumerate(zip(fit['runs'],test['runs'],strict=True)))):
            counts.update(row)
    E.require(C.report(test['runs'])==E.load(root/'summary.json'),'summary')
    print('PASS.',dict(counts),'with',C.N*3,'scalar checks')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--jobs',type=int,default=4)
    main(p.parse_args().jobs)
