"""Remove and restore the method, test cross-field irreducibility and challenge the result."""
from itertools import combinations

from .domains import FIELD, LEVELS
from .learn import FIXED, deploy, score
from .native import laboratory
from .score import geometric, saving
from .study import OUT, design, store
from ..language.study import read, entries
from ..library import require, digest


def obstruction(question):
    """Two pair exclusions compose to a pair that is allowed by the third law."""
    d = question['definition']
    if d['domain'] != FIELD:
        return None
    sites = question['hypotheses']
    laws = {frozenset([i,j]):c for i,j,c in d['laws']}
    for a,b,c in combinations(range(len(sites)),3):
        for i,j,k in [(a,b,c),(a,c,b),(b,a,c)]:
            x,y,z = [laws.get(frozenset(pair)) for pair in [(i,j),(j,k),(i,k)]]
            if not x or not y or not z:
                continue
            for v in sites[j]:
                u,w = (x*pow(v,-1,7))%7, (y*pow(v,-1,7))%7
                if u in sites[i] and w in sites[k] and u*w%7 != z:
                    return dict(sites=[i,j,k], values=[u,v,w], factors=[x,y,z])
    return None


def challenges(weights):
    # Exploratory ablations after seeing the learned emphasis on force per width.
    return dict(single=score((20,1)), drop_last=weights[:-1]+[0],
                simple=score((20,4),(11,1)), first=score((0,-1)))


def audit(lab):
    stage = OUT/'assessment'
    method = read(OUT/'training'/'method.json')
    summary = read(stage/'summary.json')
    require(read(OUT/'lock.json') == design() and summary['method'] == method['id'] and
            digest(summary) == read(OUT/'decision.json')['last']['result'], 'bad seal')
    examples, totals, interventions = {}, {}, {}
    for domain, specs in LEVELS.items():
        for level in range(1,len(specs)+1):
            name = domain+'-'+str(level)
            rec = summary['groups'][domain][level-1]
            leader = rec['control']
            tasks = list(entries(stage/(name+'.jsonl.gz')))
            require(len(tasks) == rec['n'], 'missing tasks')
            columns = ['id','planted','question']
            qs = [{k:r[k] for k in columns} for r in tasks]
            base = lab.prove(qs, {leader:FIXED[leader]})
            programs = dict(learned=deploy(read(OUT/'training'/'method.json')),
                            **challenges(deploy(method)))
            restored = lab.prove(qs,programs)
            hits = 0
            for r,b,a in zip(tasks, base, restored):
                for arm,other in [(leader,b),('learned',a)]:
                    require(other['claims'][arm] == r['claims'][arm], 'failed intervention')
                witness = obstruction(r['question'])
                if witness:
                    hits += 1
                    if 'transfer' not in examples and r['claims']['learned']['count'] > 0 and (
                        r['claims']['learned']['cost'] < r['claims'][leader]['cost']):
                        examples['transfer'] = dict(id=r['id'],level=name, witness=witness,
                                                    control=leader, fixed=r['claims'][leader],
                                                    learned=r['claims']['learned'])
            def excess(r):
                return r['claims']['learned']['cost']-r['claims'][rec['total_control']]['cost']
            loss = max(tasks,key=excess)
            if excess(loss)>examples.get('reversal',{}).get('extra',0):
                arm = rec['total_control']
                examples['reversal'] = dict(id=loss['id'],level=name,extra=excess(loss),
                                            solutions=loss['claims'][arm]['count'],arm=arm,
                                            fixed=loss['claims'][arm]['cost'],
                                            learned=loss['claims']['learned']['cost'])
            means = {k:geometric([r['claims'][k]['cost'] for r in restored]) for k in programs}
            totals[name] = dict(removals=len(tasks), restorations=len(tasks), obstructions=hits,
                                gains={k:saving(means[k],rec['geometric'][leader]) for k in means})
            interventions[name] = digest([base,restored])
    return dict(method=method['id'], cases=totals, examples=examples, hashes=interventions)


if __name__ == '__main__':
    with laboratory() as lab, lab.measure('interventions'):
        result = audit(lab)
    target = OUT/'audit.json'
    store(target, result, target.exists())
    print(result['cases'],result['examples'])
