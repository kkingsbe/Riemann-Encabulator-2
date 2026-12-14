"""Check the sealed stream using full intermediate words and the raw update verifier."""
from collections import Counter
from functools import lru_cache
import gzip
import json

import numpy as np

from ..economy.domain import row
from ..scaling.policy import digest, key, require
from .development import original, sweeps
from .domain import transfer
from .experiment import N, SCALE, UNITS, NANOS, WAVES, decode, scores, summary, totals, unpack
from .native import HERE, ARMS, TRAINED
from .reference import GROUPS, check_training, event_receipt, screen, verification as raw_cost
from .run import load, save, stream, validate

FIXED = tuple(enumerate((2,4,4,4)))
ALL = tuple(enumerate((256,)*4))


@lru_cache(500000)
def extension(args, mask, policy):
    calls = cost = 0
    for group,limit in policy:
        cost += 1
        for event in GROUPS[group]:
            count,guard,full,rejected = event_receipt(args,event)
            require(rejected==bool(mask & (1<<event)), 'proof versus truth')
            calls += 1
            cost += guard if count>limit else full
            if count<=limit and rejected:
                return 12000+event,calls,cost,verification(args,mask)
    return 0,calls,cost,0


verification = lru_cache(None)(raw_cost)


def bank(laws, pool, records):
    truth, indexed = {}, {}
    for a,b,mask,witness in records:
        args = row(laws,(a,b))
        require((mask==0)==bool(witness), 'missing success witness')
        truth[args] = mask
        indexed[a,b] = (args,mask,screen(args,mask),screen(args,mask,True))
    require(indexed.keys()=={z for values in pool.values() for z in values}, 'population')
    return pool,truth,indexed


def expected(tasks, indexed):
    n = sum(len(zs) for _,zs in tasks)
    compact = np.full(n,-2,dtype=np.int16)
    wide = compact.copy()
    hits = []
    survivors = []
    offset = 0
    for j,(_,zs) in enumerate(tasks):
        for u,z in enumerate(zs):
            args,mask,base,strong = indexed[z]
            compact[offset+u] = base
            wide[offset+u] = strong
            if base==0 or base>=16384:
                survivors.append((offset+u,j,args,mask))
            if not mask:
                break
        hits.append(int(not mask))
        offset += len(zs)
    return compact,wide,survivors,np.array(hits)


def checked_extension(policy, survivors, logs, base_work, work, counters):
    expected_log = logs['compact'].copy()
    delta = np.zeros(len(work),dtype=np.int64)
    extra = probes = saved = caught = 0
    for pos,j,args,mask in survivors:
        result,tried,charge,reduction = extension(args,mask,policy)
        if result:
            expected_log[pos] = result
            caught += 1
        extra += charge
        probes += tried
        saved += reduction
        delta[j] += charge-reduction
    require(np.array_equal(expected_log,logs['path']), 'extension certificate')
    require(np.array_equal(base_work+delta.cumsum(),work), 'incremental work')
    require(counters[-1][:3]==[len(survivors)-caught,probes,extra], 'probe counts')
    return caught,saved


def audit(out):
    fit,test = [validate(out,s) for s in ('fit','test')]
    require(fit['seed']!=test['seed'], 'seed collision')
    inventory = load(out/'inventory.json')
    with gzip.open(out/'witnesses.json.gz') as f:
        evidence = json.load(f)
    banks = {}
    for p in SCALE:
        require(digest(evidence[p])==inventory[p]['digest'], 'census drift')
        laws,pool = original() if p=='held' else transfer(out/'transfer.json',test['generator'])
        banks[p] = bank(laws,pool,evidence[p])
    metrics = {p:Counter() for p in SCALE}
    programs = Counter()
    reports = []
    archives = [stream(out,k) for k in ('fit','test','fit-times','test-times')]
    for rec,block,fit_time,test_time in zip(*archives,strict=True):
        i = rec['i']
        policy = check_training(rec,fit['seed'],banks['held'][1])
        programs[policy] += 1
        require(rec['fit']['model'][14]==block['startup'], 'training bill')
        report = scores(block,fit_time['times'],test_time['times'])
        for name,(pool,truth,indexed) in banks.items():
            data = block['panels'][name]
            m = data['n']
            families = rec['held'] if name=='held' else None
            tasks = sweeps(pool,families,key(test['seed'],i,name),WAVES)
            require(all(len(t)==m for t in tasks) and data['tasks']==digest(tasks), 'offers')
            compact,wide,survivors,hits = expected(sum(tasks,[]),indexed)
            logs = decode(data['arms'])
            require(data['offers']==len(compact) and np.array_equal(logs['compact'],compact)
                    and np.array_equal(logs['removed'],compact)
                    and np.array_equal(logs['wide'],wide), 'fixed trace')
            require(np.array_equal(unpack(data['hits'],'u1'),hits), 'first-hit availability')
            c = metrics[name]
            c['survivors'] += len(survivors)
            c['residual'] += len(survivors)-int(hits.sum())
            c['avoidable'] += sum(verification(x,v) for _,_,x,v in survivors if v)
            controls = dict(learned=policy,unguarded=tuple((g,256) for g,_ in policy),
                            bounded=FIXED,complete=ALL)
            baseline = totals(data['arms']['compact']['work'])
            for a in ARMS:
                arm = data['arms'][a]
                work = totals(arm['work'])
                times = totals(test_time['times'][name][a])
                if a=='removed':
                    require(np.array_equal(work,baseline),'removal work')
                if a in controls:
                    detected,avoided = checked_extension(controls[a],survivors,
                        dict(compact=compact,path=logs[a]),baseline,work,arm['counters'])
                    c[a+'_proofs'] += detected
                    c[a+'_saved'] += avoided
                if a=='complete':
                    require(not np.any(logs[a]>=16384), 'incomplete path proof')
                visits = int(np.sum(logs[a]!=-2))
                screened = int(np.sum((logs[a]>0)&(logs[a]<16384)))
                require(arm['counters'][-1][0]==visits-screened, 'direct calls')
                c['visits'] += visits
                c['screened'] += screened
                for label,seq,cap,price in [('work',work,UNITS,block['startup']),
                                            ('ns',times,NANOS,fit_time['times'])]:
                    price = price if a in TRAINED else 0
                    limit = cap*len(hits)*SCALE[name]
                    stop = int(np.searchsorted(seq,limit-price,side='right'))
                    z = report[name][a]
                    require(len(seq)==len(hits) and z['total_'+label]==seq[-1]+price and
                            z['cold_'+label]==seq[m-1]+price and
                            z['reuse_'+label]==seq[-1]-seq[m-1] and
                            z['covered_'+label]==hits[:stop].sum(), 'cost or coverage')
        reports.append(report)
        if len(reports)%32==0:
            print('Checked',len(reports),flush=True)
    require(len(reports)==N and summary(reports)==load(out/'summary.json'), 'summary drift')
    return dict(panels=metrics,programs=[[[list(t) for t in prog],n] for prog,n in programs.most_common()],
                visits=sum(v['visits'] for v in metrics.values()),
                screened=sum(v['screened'] for v in metrics.values()),restored=len(reports))


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path,nargs='?',default=HERE/'results')
    result = audit(dest := parser.parse_args().out)
    path = dest/'audit.json'
    if path.exists():
        require(load(path)==result,'audit drift')
    else:
        save(path,result)
    print('PASS',result['panels'])
