"""Second, prospective study. A learned library edits itself by template composition."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from random import Random
import json
import gzip
import numpy as np
from engine import Solver
from experiment import canonical, digest, seed, signature, targets, DOMAINS
from problems import generate, HERE

CFG=json.loads((HERE/'portfolio.json').read_text())
KEEP=-1
ARMS=('recursive','fixed','restart')


def random_template(rng):
    return tuple(KEEP if rng.random()<0.35 else rng.randrange(8) for _ in range(8))


def apply(template,target):
    # Same operator for an edit of a solver and an edit of an editor template.
    if len(template)!=8 or len(target)!=8:
        raise ValueError('width')
    return tuple(t if e==KEEP else e for e,t in zip(template,target))


def proposals(library,source,key):
    # Four novel immigrants and twelve compositions. Even the fixed control
    # edits the current library. Only its source of mutations is frozen.
    rng=Random(key)
    fresh=[random_template(rng) for _ in range(4)]
    for i in range(12):
        a,b=rng.randrange(8),rng.randrange(8)
        pattern=list(apply(source[a],library[b]))
        pattern[rng.randrange(8)]=rng.randint(-1,7)
        fresh.append(tuple(pattern))
    return fresh


def design(key,fit):
    domains=CFG['train_domains'] if fit else DOMAINS
    count=CFG['fit_per_domain'] if fit else CFG['test_per_domain']
    for domain in domains:
        for j in range(count):
            problem=generate(domain,seed(key,domain,j,'problem'),fit)
            donor=targets(seed(key,domain,j,'donor'))[j%4]
            yield domain, Solver(problem),donor


def choose(suite,candidates):
    # Each vector records exact savings on the same development tasks.
    # Greedily cover the remaining savings, retaining complementary methods.
    rows=[]
    for _,solver,donor in suite:
        baseline=solver.run(donor)[0]
        rows.append([max(0,baseline-solver.run(apply(p,donor))[0])*100000//baseline
                     for p in candidates])
    values=np.array(rows,dtype=np.int64)
    best=np.zeros(len(rows),dtype=np.int64)
    chosen=[]
    for _ in range(8):
        gains=np.maximum(values-best[:,None],0).sum(axis=0)
        gains[chosen]=-1
        index=int(np.argmax(gains))
        chosen.append(index)
        best=np.maximum(best,values[:,index])
    return [candidates[i] for i in chosen],chosen


def fit_one(idx):
    key=seed(CFG['development_seed'],idx)
    rng=Random(key)
    initial=[random_template(rng) for _ in range(8)]
    histories={a:[initial] for a in ARMS}
    decisions=[]
    for g in range(CFG['generations']):
        schedule=seed(key,g)
        suite=list(design(schedule,True))
        picks={}
        for arm in ARMS:
            parent=histories[arm][-1]
            if arm=='restart':
                r=Random(schedule)
                candidates=[random_template(r) for _ in range(16)]
            else:
                source=parent if arm=='recursive' else initial
                candidates=proposals(parent,source,schedule)
            child,selection=choose(suite,parent+candidates)
            histories[arm].append(child)
            picks[arm]=selection
        if any(s.calls!=len(ARMS)*25 for _,s,_ in suite):
            raise RuntimeError('unequal development budgets')
        decisions.append(picks)
    return dict(lineage=idx,history=histories,picks=decisions)


def test_one(args):
    archive,test_seed=args
    idx=archive['lineage']
    key=seed(test_seed,'new-portfolio-test',idx)
    history=archive['history']
    policies={'initial':history['recursive'][0],'sweep':[[i]*8 for i in range(8)]}
    for arm in ARMS:
        for g,library in enumerate(history[arm][1:],1):
            policies[f'{arm}-{g}']=library
    rows=[]
    for i,(domain,solver,target) in enumerate(design(key,False)):
        record=dict(lineage=idx,domain=domain,index=i,target=target,base=solver.run(target),out={})
        for name,library in policies.items():
            options=[record['base']]+[solver.run(apply(t,target)) for t in library]
            winner=min(range(len(options)),key=lambda j:options[j][0])
            record['out'][name]=(winner,options[winner])
        if solver.calls!=len(policies)*8+1:
            raise RuntimeError('unequal test budgets')
        rows.append(record)
    return rows


def files():
    return {**signature(),**{f:digest((HERE/f).read_bytes()) for f in ('portfolio.py','portfolio.json')}}


def report(rows):
    n=CFG['lineages']
    end=CFG['generations']
    names=set(rows[0]['out'])|{'base'}
    costs={name:np.zeros((n,len(DOMAINS)),dtype=np.int64) for name in names}
    counts=np.zeros((n,len(DOMAINS)),dtype=int)
    for r in rows:
        slot=(r['lineage'],DOMAINS.index(r['domain']))
        costs['base'][slot]+=r['base'][0]
        counts[slot]+=1
        for name,(_,value) in r['out'].items():
            costs[name][slot]+=value[0]
    if not (counts==CFG['test_per_domain']).all():
        raise ValueError('incomplete result')
    draws=np.random.default_rng(3302).integers(n,size=(10000,n))
    def compare(a,b):
        gap=(1-costs[a]/costs[b])*100
        paired=gap.mean(axis=1)
        return dict(mean=paired.mean().item(), domains=dict(zip(DOMAINS,gap.mean(axis=0).tolist())),
                    ci=np.percentile(paired[draws].mean(axis=1),[2.5,97.5]).tolist(),
                    positive_runs=int((paired>0).sum()))
    final=f'recursive-{end}'
    results={name:compare(final,name) for name in sorted(names) if name!=final}
    stages=['initial']+[f'recursive-{j+1}' for j in range(end)]
    improvements=[compare(a,b) for a,b in zip(stages[1:],stages)]
    chain=any(all(x['mean']>0 for x in improvements[j:j+3]) for j in range(end-2))
    passed=chain and results['sweep']['mean']>0 and all(
        results[k]['ci'][0]>0 and min(results[k]['domains'].values())>0
        for k in ['initial',f'fixed-{end}'])
    return dict(passed=passed,three_positive_steps=chain,pairs=len(rows),transitions=improvements,
                final_vs=results,vs_initial={x:compare(x,'initial') for x in stages},
                totals={k:v.sum(axis=0).tolist() for k,v in sorted(costs.items())})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['fit','test'])
    parser.add_argument('directory',type=Path)
    parser.add_argument('--seed')
    parser.add_argument('--jobs',type=int,default=6)
    args=parser.parse_args()
    folder=args.directory
    folder.mkdir(parents=True,exist_ok=True)
    archive=folder/'archive.json'
    with ProcessPoolExecutor(args.jobs) as pool:
        if args.stage=='fit':
            if args.seed or archive.exists():
                parser.error('use a fresh folder without a test seed')
            runs=list(pool.map(fit_one,range(CFG['lineages'])))
            with archive.open('xb') as f:
                f.write(canonical(dict(files=files(),runs=runs)))
            print('frozen',digest(archive.read_bytes()))
        else:
            if not args.seed:
                parser.error('supply a new holdout seed after freeze')
            data=json.loads(archive.read_bytes())
            if data['files']!=files():
                raise ValueError('modified protocol')
            batches=pool.map(test_one,[(a,args.seed) for a in data['runs']])
            results=[r for b in batches for r in b]
            payload=canonical(dict(seed=args.seed,archive=digest(archive.read_bytes()),rows=results))
            with (folder/'pairs.json.gz').open('xb') as f:
                f.write(gzip.compress(payload,compresslevel=9,mtime=0))
            summary=report(results)
            (folder/'report.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
            print('passed',summary['passed'],len(results),'pairs')
            for k in ['initial','fixed-6','restart-6','sweep','base']:
                print(k,summary['final_vs'][k])


if __name__=='__main__':
    main()
