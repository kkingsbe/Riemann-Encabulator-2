"""Reconstruct the stored choices and scores, including every mathematical witness."""
from collections import Counter
from random import Random
import argparse
import experiment
import information
from editor import (HERE, RUNS, GROUPS, TEST_GROUPS, GENERATIONS, POLICIES, key, canonical,
                    digest, load, require, partition, episodes, verify, graph_suite, fresh)
from independent import solve



def draws(parent, seed):
    rng = Random(key(seed,'slate'))
    orig = bytearray(parent.to_bytes(8,'little'))
    vals = []
    while len(vals)<64:
        j,value = rng.randrange(8),rng.randrange(256)
        v = orig.copy()
        v[j] = value
        q = int.from_bytes(v,'little')
        if q!=parent and q not in vals:
            vals.append(q)
    return vals


def inspect(log, seed, training):
    require(log['seed']==seed and fresh(key(seed,'pupils'))==log['pool'],'pupil')
    j = min(range(4),key=log['baseline'].__getitem__)
    require(j==log['start'],'wrong parent')
    parent = log['pool'][j]
    deck = draws(parent, seed)
    used = set()
    costs = {u:[a,b] for u,a,b in log['costs']}
    for label,picks in log['picks'].items():
        require(len(picks)==len(set(picks))==8 and min(picks)>=0 and max(picks)<64,'budget')
        if label=='random' or (training and label in ('passive','reset')):
            require(picks==list(range(8)),'random picks')
        if training:
            require(picks[:2]==[0,1],'missing exploration')
        else:
            ranked = [(log['baseline'][j],parent)]+[(costs[k],deck[k]) for k in picks]
            winner = min(ranked,key=lambda q:q[0])[1]
            require(winner==log['selected'][label],'choice')
        used.update(picks)
    require(used==set(costs) and len(costs)==len(log['costs']),'cost coverage')
    if not training:
        require(log['selected']['unedited']==parent and
                log['selected']['cross']==int.from_bytes(bytes([11,0,64]+[224]*5),'little'),'reference')


def audit(followup=False):
    ROOT = HERE/('info_run' if followup else 'results')
    X = information if followup else experiment
    policies = information.ARMS if followup else POLICIES
    fit = load(ROOT/'fit.json.gz')
    test = load(ROOT/'holdout.json.gz')
    require(fit['files']==X.files() and fit['seed']!=test['seed'] and
            digest(canonical(fit))==test['fit'],'provenance')
    require(len(fit['runs'])==len(test['runs'])==RUNS,'runs')
    hits = Counter()
    total = 0
    for i,(r,t) in enumerate(zip(fit['runs'],test['runs'],strict=True)):
        require(i==r['i']==t['i'],'index')
        k = key('information' if followup else 'study-six',fit['seed'],i)
        split = partition(k)
        require(r['split']==split and not set(split['train']+split['adapt']).intersection(
            split['held']+split['held5']),'split')
        require(len(r['history'])==GENERATIONS,'generations')
        for g,h in enumerate(r['history']):
            require(len(h['logs'])==GROUPS,'training groups')
            for q,b in enumerate(h['logs']):
                require(set(b['picks'])==set(policies),'training arms')
                inspect(b,key(k,'practice',g,q),True)
        k = key('examination',test['seed'],i)
        require(len(t['classrooms'])==TEST_GROUPS,'test groups')
        for q,b in enumerate(t['classrooms']):
            inspect(b,key(k,'fresh',q),False)
        graph, oracle, edges = graph_suite(key(k,'graphs'),16,96)
        planned = [episodes(4,split['held'],8,96,key(k,4)),
                   episodes(5,split['held5'],8,256,key(k,5)),graph]
        require(canonical([planned,edges])==canonical([t['rows'],t['graphs']]),'bad test data')
        require(t['programs']==sorted({p for b in t['classrooms'] for p in b['selected'].values()}),
                'program coverage')
        for field,rows in enumerate(t['rows']):
            total += len(t['programs'])*len(rows)
            successes = Counter()
            seen = set()
            firsts = {}
            for u,v,word,first in t['wins'][field]:
                require((u,v) not in seen and 0<=u<len(t['programs']) and 0<=v<len(rows),'index')
                seen.add((u,v))
                width,r,s,_,limit = rows[v]
                require(4<=first<=limit and word>=0,'first')
                if width:
                    verify(width,word*2,r,s)
                else:
                    require(word<32768 and oracle[r,word]==0,'incorrect max cut')
                successes[t['programs'][u]]+=1
                firsts[u,v] = (word,first)
                hits[width]+=1
            for a,x in t['scores'].items():
                count = sum(successes[c['selected'][a]] for c in t['classrooms'])
                require(x[field]==count/(len(rows)*TEST_GROUPS),'score mismatch')
            # Independent Python replay of one predetermined episode per field and run.
            u,v = i%len(t['programs']), i%len(rows)
            cost,word,first = solve(t['programs'][u],rows[v],edges)
            require(firsts.get((u,v))==((word,first) if cost==0 else None),'sample drift')
    require(X.report(test['runs'])==load(ROOT/'summary.json'),'statistical summary')
    print('PASS.',total,'program-episode tests,',dict(hits),'certified hits,',3*RUNS,'scalar checks')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--information',action='store_true')
    audit(p.parse_args().information)
