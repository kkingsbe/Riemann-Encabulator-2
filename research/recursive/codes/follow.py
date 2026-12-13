"""Post-score interventions and exact averaging over held-out card draws."""
from concurrent.futures import ProcessPoolExecutor
from math import comb
import json
from pathlib import Path
from unittest.mock import patch
import numpy as np
import learn as L
from learn import ARMS, STEPS, CONFIG, key, bank_at, digest, canonical, lift
from truth import HERE, REPS, scan, verify
from study import read, dump, FINAL, measure, hashes

ROOT = HERE/'results'
I = 3  # Chosen after disclosure: a successful G5 code edits itself at G6.
PARENT, CHILD = 35976, 51336


def require(value):
    if not value:
        raise ValueError('inconsistent record')


def rerun(run, mode):
    # Preserve the candidate stream and allow skipped candidates to be replaced.
    i, train, start = run['i'], run['train'], run['start']
    op = L.compose4
    def gate(b,args):
        if mode=='one' and b==PARENT and args[1]==PARENT:
            return 0
        if mode=='donor' and b==PARENT:
            return 0
        if mode=='no_self' and b not in start and b in args:
            return 0
        return op(b,args)
    bank = start if mode=='no_self' else bank_at(run,'recursive',STEPS-1)
    record = []
    for g in range(1 if mode=='no_self' else STEPS, STEPS+1):
        with patch.object(L,'compose4',gate):
            new, tries = L.proposals('recursive',bank,start,key(CONFIG['seed'],'train',i,g))
        fs = bank + list(new)
        hits = L.evaluate(fs,train)
        desc = L.descendants(fs,train)
        bank = L.select(fs, hits, desc)
        record.append(dict(g=g, bank=bank, tries=tries, batch=digest(canonical(new))))
    return record


def intervene(args):
    run, rows, small = args
    i = run['i']
    controls = ['no_self']
    if i==I:
        controls += ['intact','one','donor','restored']
    treatments = {}
    for mode in controls:
        trace = rerun(run,mode)
        bank = trace[-1]['bank']
        scores = [measure(row['width'],bank,row['cards'],row['test'],small) for row in rows]
        if mode in ('intact','restored'):
            require(trace[-1]['batch']==run['histories']['recursive'][-1]['batch'])
            require(bank==rows[0]['banks'][FINAL])
            require(canonical(scores)==canonical([row['out'][FINAL] for row in rows]))
        treatments[mode] = dict(trace=trace, sources=[s['sources'] for s in scores],
                                results=digest(canonical(scores)))
    return treatments


def all_cards(item):
    b,k = item
    cards = [(slot,a) for slot in range(4) for a in L.shapes(k-3)]
    encoded = [lift(b,slot,a,k-3) for slot,a in cards]
    # Retrospective marginalization. No search or training receives these labels.
    hits = scan(k,encoded,L.RULES)
    masks = {}
    for ix,pairs in enumerate(hits):
        for r,s in pairs:
            verify(k,encoded[ix],r,s)
            u=REPS[r]
            masks[u] = masks.get(u,0) | (1<<ix)
    return b,k,masks


def paired(A,B):
    d = np.array(A)-np.array(B)
    ids = np.random.default_rng(4100).integers(0,len(d),size=(10000,len(d)))
    return dict(pp=float(d.mean()),ci=np.percentile(d[ids].mean(axis=1),[2.5,97.5]).tolist(),
                wins=int((d>1e-9).sum()),ties=int((abs(d)<=1e-9).sum()),losses=int((d< -1e-9).sum()))


def main(jobs):
    raw=read(ROOT/'fit.json.gz')
    fit=json.loads(raw)
    trial=json.loads(read(ROOT/'holdout.json.gz'))
    require(fit['files']==hashes() and trial['fit']==digest(raw))
    short={(REPS[r],REPS[s]) for _,_,r,s in fit['catalogue']}
    batches=[(run,trial['rows'][2*i:2*i+2],short) for i,run in enumerate(fit['runs'])]
    with ProcessPoolExecutor(jobs) as pool:
        treatments=list(pool.map(intervene,batches))
        print('spot check', {k:v['sources'] for k,v in treatments[I].items()},flush=True)
        names = ['initial', 'fixed-6', 'mutation-6', 'restart-6', 'catalogue', FINAL, 'no_self']
        inputs = []
        for (run,rows,_),tx in zip(batches,treatments,strict=True):
            banks={a:rows[0]['banks'][a] for a in names if a!='no_self'}
            banks['no_self']=tx['no_self']['trace'][-1]['bank']
            inputs.append(banks)
        operators=sorted({f for t in inputs for b in t.values() for f in b})
        print(len(operators),'distinct operators', flush=True)
        masks={(b,k):m for b,k,m in pool.map(all_cards,[(f,k) for f in operators
                        for k in CONFIG['widths']],chunksize=3)}
    sampling={a:[] for a in names}
    exact={a:[] for a in names}
    # Draw without replacement. For h successful cards in a deck of d the
    # probability of never drawing a success is choose(d-h,32)/choose(d,32).
    for (run,rows,_),tx,banks in zip(batches,treatments,inputs,strict=True):
        for a,bank in banks.items():
            realized=expected=denom=0
            for pos,row in enumerate(rows):
                k=row['width']
                eligible=sorted({REPS[x] for x in row['test']})
                d=4*len(L.shapes(k-3))
                count=CONFIG['cards']
                actual=tx[a]['sources'][pos] if a=='no_self' else row['out'][a]['sources']
                realized+=len(actual)
                denom+=len(eligible)
                # Check every realized sample against the entire deck.
                full_cards=[(j,p) for j in range(4) for p in L.shapes(k-3)]
                sampled=sum(1<<full_cards.index(tuple(c)) for c in row['cards'])
                for u in eligible:
                    union=0
                    for b in bank:
                        union |= masks[b,k].get(u,0)
                    require(bool(sampled&union)==(u in actual))
                    expected+=1-comb(d-union.bit_count(),count)/comb(d,count)
            sampling[a].append(100*realized/denom)
            exact[a].append(100*expected/denom)
    def results(values):
        return {a:dict(percent=float(np.mean(v)),per_split=v,
                       final_minus=paired(values[FINAL],v)) for a,v in values.items()}
    data=dict(operators=operators,interventions=treatments,
              drawn=results(sampling),averaged=results(exact))
    for col in ['drawn','averaged']:
        for name,v in data[col].items():
            print(col,name,round(v['percent'],4),v['final_minus'])
    return data


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--jobs',type=int,default=6)
    p.add_argument('--record',action='store_true')
    args=p.parse_args()
    data=main(args.jobs)
    target=ROOT/'intervention.json.gz'
    if args.record:
        dump(target,data)
    else:
        require(canonical(data)==read(target))
        print('PASS. Interventions and deck averages reproduced.')
