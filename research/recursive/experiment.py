"""Two-stage experiment. Task feedback, meta feedback and post-freeze tests are separate."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
from random import Random

from engine import GREEDY, INITIAL, Solver, edit, random_program
from problems import HERE, generate

SPEC = json.loads((HERE/'protocol.json').read_text())
ARMS = ('recursive','fixed','restart')
DOMAINS = ('ca','ode','graph')


def digest(s):
    return hashlib.sha256(s).hexdigest()


def canonical(x):
    return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()


def seed(*parts):
    return int(digest(canonical(parts))[:16],16)


def schedule(key):
    return [seed(key,j) for j in range(SPEC['trials'])]


def episode(key,domain,train):
    n=SPEC['tasks_per_split']
    solvers=[Solver(generate(domain,seed(key,'instance',i),train)) for i in range(2*n)]
    return solvers[:n],solvers[n:]


def targets(key):
    # A unit-cost heuristic, a cost-aware heuristic and two new nonuniform targets.
    rng=Random(seed(key,'targets'))
    return [(0,)*8,GREEDY,random_program(rng),random_program(rng)]


def cost(setup,program):
    return sum(s.run(program)[0] for s in setup)


def search(policy, donor, feedback, key):
    return edit(policy,donor,lambda p:cost(feedback,p),schedule(key))


def train_one(index):
    base = seed(SPEC['development_seed'],index)
    history={arm:[INITIAL] for arm in ARMS}
    steps=[]
    for g in range(1,SPEC['generations']+1):
        key=seed(base,'generation',g)
        donors=targets(key)
        suite=[episode(seed(key,'dev',i),'ca',True) for i in range(len(donors))]
        def fitness(editor):
            score=0
            for i,(feedback,validation) in enumerate(suite):
                output=search(editor,donors[i],feedback,seed(key,'edit',i))
                score+=cost(validation,output)
            return score
        changes={}
        for arm in ARMS:
            parent=history[arm][-1]
            # The child becomes both the editor AND the next target of self-edits.
            # In the fixed control only the outer mutation mechanism stays frozen.
            source={'recursive':parent,'fixed':INITIAL,'restart':(3,)*8}[arm]
            trace=[]
            child=edit(source,parent,fitness,schedule(seed(key,'outer')),trace)
            history[arm].append(child)
            changes[arm]=trace
        calls=sum(s.calls for pair in suite for batch in pair for s in batch)
        expected=len(ARMS)*(SPEC['trials']+1)*len(donors)*SPEC['tasks_per_split']*(SPEC['trials']+2)
        if calls!=expected:
            raise RuntimeError('budget discrepancy')
        steps.append(dict(generation=g,trace=changes,solver_calls=calls))
    return dict(lineage=index,history=history,steps=steps)


def evaluate_one(args):
    archive,holdout=args
    index=archive['lineage']
    results=[]
    for domain in DOMAINS:
        for rep in range(SPEC['batches']):
            key=seed(holdout,'test',index,domain,rep)
            for j,donor in enumerate(targets(key)):
                testkey=seed(key,'pair',j)
                feedback,test=episode(testkey,domain,False)
                options={'original':INITIAL,'random':(3,)*8}
                for arm in ARMS:
                    for g,program in enumerate(archive['history'][arm][1:],1):
                        options[f'{arm}-{g}']=tuple(program)
                def measure(solver):
                    return [s.run(solver) for s in test]
                row=dict(lineage=index,domain=domain,batch=rep,target=j,donor=donor,
                         base=measure(donor),editors={})
                for name,policy in options.items():
                    after=search(policy, donor,feedback,testkey)
                    row['editors'][name]=[after,measure(after)]
                # Strong deterministic baseline: try every homogeneous tactic.
                champion=min([donor]+[(i,)*8 for i in range(8)],key=lambda x:cost(feedback,x))
                row['editors']['sweep']=[champion,measure(champion)]
                if any(s.calls!=(len(options)+1)*(1+SPEC['trials']) for s in feedback):
                    raise RuntimeError('editing budget discrepancy')
                if any(s.calls!=len(options)+2 for s in test):
                    raise RuntimeError('test budget discrepancy')
                results.append(row)
    return results


def signature():
    names=['experiment.py','engine.py','problems.py','panel.py','protocol.json',
           'report.py','../accumulation/ca/classes.json']
    return {n:digest((HERE/n).read_bytes()) for n in names}


def verify_archive(archive):
    if archive['files']!=signature():
        raise ValueError('software or protocol changed since freeze')
    if [a['lineage'] for a in archive['runs']]!=list(range(SPEC['lineages'])):
        raise ValueError('incomplete archive')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=['fit','test'])
    p.add_argument('directory',type=Path)
    p.add_argument('--seed',help='Fresh evaluation seed, chosen after fitting')
    p.add_argument('--jobs',type=int,default=4)
    a=p.parse_args()
    a.directory.mkdir(parents=True,exist_ok=True)
    snapshots=a.directory/'archive.json'
    if a.stage=='fit':
        if snapshots.exists() or a.seed is not None:
            p.error('use a fresh output directory and no test seed')
        with ProcessPoolExecutor(a.jobs) as pool:
            runs=list(pool.map(train_one,range(SPEC['lineages'])))
        payload=canonical(dict(files=signature(),runs=runs))
        with snapshots.open('xb') as out:
            out.write(payload)
        print('frozen archive',digest(payload))
    else:
        if not a.seed:
            p.error('pass --seed after freezing')
        payload=snapshots.read_bytes()
        archive=json.loads(payload)
        verify_archive(archive)
        with ProcessPoolExecutor(a.jobs) as pool:
            batches=pool.map(evaluate_one,[(r,a.seed) for r in archive['runs']])
            rows=[row for batch in batches for row in batch]
        import gzip
        result=canonical(dict(seed=a.seed,archive=digest(payload),rows=rows))
        with (a.directory/'pairs.json.gz').open('xb') as out:
            out.write(gzip.compress(result,compresslevel=9,mtime=0))
        print('pairs',len(rows),'decompressed report',digest(result))


if __name__=='__main__':
    main()
