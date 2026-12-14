"""Alternate replay runner. Reconstruct each fork from its own saved parent.

This runner does not call study.study, trial.train, trial.examine, paired or
the original bootstrap routine. The symbolic programs and numerical procedures
are shared. audit.py separately checks them by literal expansion and balanced
evaluation of every input.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .engine import execute, apply
from .problems import source, practice, exam, crossing
from .solve import prove
from .study import OUT, N
from ..library import require, digest
from ..language.study import read, entries


def reproduce(job):
    seed,f,i,probe,doc = job
    root = digest([seed,f,i])
    law = source(root,f)
    words = practice(law,root)
    require(doc['root']==root and [w.hex() for w in words]==doc['words'],'practice differs')

    def play(book,start,events,mode,hidden=0):
        result = [book]
        for j,e in enumerate(events,start):
            actual = execute(result[-1],words[j],mode,digest([root,j]),hidden if j==start else 0)
            require(e==actual,'different proposal')
            result.append(apply(result[-1],actual))
        return result

    methods = {}
    for arm,path in reversed(list(doc['branches'].items())):
        methods[arm] = play([],0,path,arm)
    parents = methods['recursive']
    for n in (2,1):
        fork = doc['forks'][str(n)]
        for k in ('greedy','wide','mute','remove'):
            base = parents[n-int(k=='remove')]
            active = 'recursive' if k in ('mute','remove') else k
            mask = len(parents[n])-len(parents[n-1]) if k=='mute' else 0
            methods[k+'@'+str(n)] = play(base,n,fork[k],active,mask)
    token = digest([probe,root])
    tasks = [exam(law,f,token,k) for k in range(3)]+[crossing(law,f,token)]
    answers = {}
    def solve(book,k=2):
        addr = digest(book),k
        if addr not in answers:
            answers[addr] = prove(tasks[k],book)
        return answers[addr]

    # Count milestones from fresh results, without loading any published scores.
    stats = Counter()
    full = ('recursive','greedy','pairs','memory','wide','random')
    for n,test in [(2,'A_to_B'),(3,'B_to_C')]:
        pairs = {a:methods[a][n-1:n+1] for a in full}
        for fork in ('greedy','wide','mute','remove'):
            pairs['fork_'+fork] = methods[fork+'@'+str(n-1)][:2]
        for arm,(before,after) in pairs.items():
            a,b = solve(before)['products'],solve(after)['products']
            stats[test,arm] = int(20*b<=19*a and b<=(511 if n==2 else 204))
    for arm in (*full,'literal'):
        book = methods[arm][3] if arm!='literal' else []
        work = [solve(book,k)['total'] for k in range(4)]
        train = sum(sum(e['work'].values()) for e in doc['branches'].get(arm,[])[:3])
        stats['net',arm] = train+sum(work)
        stats['transfer',arm],stats['cross',arm] = work[2:]
    stats['C_over_B','recursive'] = solve(parents[3])['total']
    stats['C_over_B','B'] = solve(parents[2])['total']
    return stats


def run(out,workers):
    seed = read(out/'training-key.json')['key']
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for f in ('routes','linear'):
            probe = read(out/f/'test-key.json')['key']
            jobs = ((seed,f,i,probe,doc) for i,doc in enumerate(entries(out/f/'training.jsonl.gz')))
            sums = Counter()
            for count,row in enumerate(pool.map(reproduce,jobs),1):
                sums.update(row)
            require(count==N,'incomplete')
            published = read(out/f/'summary.json')['tests']
            require(sums=={(k,arm):result for k,test in published.items()
                           for arm,result in test['totals'].items()},'outcomes differ')
            print(f,count,'research histories and six comparisons reproduced',flush=True)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=OUT)
    p.add_argument('--workers',type=int,default=4)
    args = p.parse_args()
    run(args.out,args.workers)
