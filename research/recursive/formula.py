"""Third study. Rewrites in a multiplicative algebra of search priorities."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from random import Random
import gzip
import json
import numpy as np

from engine import Solver, reduce_rows
from experiment import DOMAINS, canonical, seed, digest
from panel import HERE
from problems import generate, check
import portfolio

CFG=json.loads((HERE/'formula.json').read_text())
BASE=[tuple(s*int(i==j) for j in range(4)) for i in range(4) for s in (1,-1)]
TARGETS=((1,-1,0,0),(1,0,0,0),(0,-1,1,0),(0,-1,0,1))
# Fixed familiar priorities, including cost, scarcity and combinations.
SWEEP=TARGETS+((2,-1,0,0),(1,-2,0,0),(1,-1,1,0),(1,-1,0,1))
DIRECTIONS=tuple(tuple(v*3 for v in p) for p in BASE)


def apply(patch,target):
    return tuple(a+b for a,b in zip(patch,target,strict=True))


def describe(patch):
    return ' * '.join(f'{name}^{exp}' for name,exp in zip(
        ('gain','price','rarity','need'),patch,strict=True) if exp) or '1'


class AlgebraSolver(Solver):
    def features(self,mask):
        tables,needs=self.states[mask]
        scarcity=[65536//max(sum(map(bool,m)),1) for m in tables]
        options=[]
        for i,c in enumerate(self.task.cost):
            active=[j for j,m in enumerate(tables) if m[i]]
            if active:
                options.append((i,len(active),c,sum(scarcity[j] for j in active),
                                sum(needs[j] for j in active)))
        return options

    def select(self,mask,expression):
        if mask not in self.actions:
            self.actions[mask]=self.features(mask)
        # Compare rational monomials by cross multiplication, including ties.
        best=None
        a,b,d,e=expression
        for i,g,c,r,h in self.actions[mask]:
            numerator=denominator=1
            for x,k in ((g,a),(c,b),(r,d),(h,e)):
                if k>0:
                    numerator*=x**k
                elif k<0:
                    denominator*=x**(-k)
            if best is None or (numerator*low,g,-c,-i)>(high*denominator,*tie):
                best=i
                high,low,tie=numerator,denominator,(g,-c,-i)
        if best is None:
            raise ValueError('no progress')
        return best

    def run(self,expression):
        if len(expression)!=4 or not all(type(z)==int and abs(z)<=128 for z in expression):
            raise ValueError('expression outside finite experiment')
        self.calls+=1
        mask=0
        while any(self.states[mask][1]):
            i=self.select(mask,expression)
            nxt=mask|(1<<i)
            if nxt not in self.states:
                tables,needs=self.states[mask]
                self.states[nxt]=(tuple(reduce_rows(m,i) for m in tables),
                                  tuple(v-int(bool(m[i])) for v,m in zip(needs,tables)))
            mask=nxt
        if mask not in self.panels:
            picks=tuple(i for i in range(len(self.task.cost)) if mask>>i&1)
            self.panels[mask]=check(self.task,picks),picks
        return self.panels[mask]


def inputs(key,fit):
    for domain in (CFG['train_domains'] if fit else DOMAINS):
        for i in range(CFG['fit_per_domain'] if fit else CFG['test_per_domain']):
            instance=generate(domain,seed(key,domain,i),fit)
            yield domain,AlgebraSolver(instance),TARGETS[i%4]


def propose(library,source,key):
    rng=Random(key)
    # Identical pair draws and one shared random primitive shift on alternate trials.
    result=[]
    for i in range(16):
        v=apply(rng.choice(source),rng.choice(library))
        result.append(v if i%2 else apply(rng.choice(BASE),v))
    return result


def select_library(suite,candidates):
    values=[]
    for _,solver,target in suite:
        cost=solver.run(target)[0]
        values.append([max(0,cost-solver.run(apply(d,target))[0])*100000//cost
                       for d in candidates])
    # Marginal test savings. Preserve the earlier template on a tie.
    values=np.asarray(values,dtype=np.int64)
    current=np.zeros(len(values),dtype=np.int64)
    chosen=[]
    for _ in range(8):
        scores=np.maximum(values-current[:,None],0).sum(axis=0)
        scores[chosen]=-1
        j=int(np.argmax(scores))
        chosen.append(j)
        current=np.maximum(current,values[:,j])
    return [candidates[i] for i in chosen],chosen


def fit_one(index):
    key=seed(CFG['development_seed'],index)
    history={arm:[BASE] for arm in portfolio.ARMS}
    trace=[]
    for g in range(CFG['generations']):
        k=seed(key,g)
        suite=list(inputs(k,True))
        chosen={}
        for arm in history:
            lib=history[arm][-1]
            if arm=='restart':
                rng=Random(k)
                proposals=[tuple(rng.randint(-3,3) for _ in range(4)) for _ in range(16)]
            else:
                proposals=propose(lib,lib if arm=='recursive' else BASE,k)
            new,chosen[arm]=select_library(suite,lib+proposals)
            history[arm].append(new)
        if any(s.calls!=3*25 for _,s,_ in suite):
            raise RuntimeError('development budget')
        trace.append(chosen)
    return dict(lineage=index,history=history,picks=trace)


def test_one(args):
    archive,test_seed=args
    index=archive['lineage']
    key=seed(test_seed,'formula-test',index)
    libraries={'initial':BASE,'directions':DIRECTIONS,'sweep':SWEEP}
    for arm,states in archive['history'].items():
        libraries.update({f'{arm}-{i}':lib for i,lib in enumerate(states) if i})
    records=[]
    for i,(domain,solver,target) in enumerate(inputs(key,False)):
        base=solver.run(target)
        row=dict(lineage=index,index=i,domain=domain,target=target,base=base,out={})
        for name,templates in libraries.items():
            formulas=templates if name=='sweep' else [apply(t,target) for t in templates]
            panels=[base]+[solver.run(f) for f in formulas]
            winner=min(range(len(panels)),key=lambda j:panels[j][0])
            row['out'][name]=(winner,panels[winner])
        if solver.calls!=8*len(libraries)+1:
            raise RuntimeError('test budget')
        records.append(row)
    return records


def files():
    return {**portfolio.files(),**{k:digest((HERE/k).read_bytes()) for k in ('formula.py','formula.json')}}


def report(rows):
    for k in ('generations','lineages','test_per_domain','trials'):
        if portfolio.CFG[k]!=CFG[k]:
            raise ValueError('unequal design')
    s=portfolio.report(rows)
    s['passed']=s['passed'] and s['final_vs']['directions']['mean']>0
    return s


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=['fit','test'])
    p.add_argument('directory',type=Path)
    p.add_argument('--seed')
    p.add_argument('--jobs',type=int,default=6)
    a=p.parse_args()
    a.directory.mkdir(parents=True,exist_ok=True)
    archive=a.directory/'archive.json'
    with ProcessPoolExecutor(a.jobs) as pool:
        if a.stage=='fit':
            if archive.exists() or a.seed:
                p.error('use an empty directory with no seed')
            runs=list(pool.map(fit_one,range(CFG['lineages'])))
            with archive.open('xb') as out:
                out.write(canonical(dict(files=files(),runs=runs)))
            print('frozen',digest(archive.read_bytes()))
        else:
            data=json.loads(archive.read_bytes())
            if not a.seed or data['files']!=files():
                raise ValueError('missing seed or input mismatch')
            batches=pool.map(test_one,[(a_run,a.seed) for a_run in data['runs']])
            rows=[r for b in batches for r in b]
            payload=canonical(dict(seed=a.seed,archive=digest(archive.read_bytes()),rows=rows))
            with (a.directory/'pairs.json.gz').open('xb') as out:
                out.write(gzip.compress(payload,compresslevel=9,mtime=0))
            summary=report(rows)
            (a.directory/'report.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
            print('passed',summary['passed'],len(rows),'pairs')
            for k in ['initial','fixed-6','restart-6','sweep','directions','base']:
                print(k,summary['final_vs'][k])


if __name__=='__main__':
    main()
