"""Frozen tests. The paired sampling unit is a complete research run."""
from statistics import mean
import numpy as np

from .engine import ARMS, CONTROLS
from .problems import FAMILIES, LENGTHS
from .trial import FORKS, RIVALS, export
from ..library import require, digest

TARGETS = (2,8,20)
DRAWS = 12000
ENDPOINTS = ('A_to_B','B_to_C','C_over_B','transfer','cross','net')


def useful(cost, parent, step):
    return int(cost*TARGETS[step-1]<=LENGTHS[-1]-1 and 100*cost<=95*parent)


def paired(doc,review):
    require(doc['root']==review['root'] and doc['family']==review['family'],'unpaired')
    def receipt(k):
        return review['receipts'][review['uses'][k]]
    def size(k):
        return receipt(k)['products']
    def final(arm,i):
        return receipt(arm+'3' if i==2 and arm!='literal' else arm+'/'+str(i))
    outcomes = {}
    practice = {}
    products = {}
    horizon = {}
    for arm in ARMS:
        sizes = [LENGTHS[-1]-1]+[size(arm+str(i+1)) for i in range(len(doc['branches'][arm]))]
        products[arm] = sizes[1:]
        outcomes[arm] = [useful(sizes[i],sizes[i-1],i) for i in (1,2,3)]
        practice[arm] = [sum(e['work'].values()) for e in doc['branches'][arm]]
        horizon[arm] = [receipt(arm+str(i+1))['total']+sum(practice[arm][:i+1])
                        for i in range(len(sizes)-1)]
    tests, costs, withdrawn = {}, {}, {}
    for i,label in enumerate(ENDPOINTS[:2],1):
        values = {arm:outcomes[arm][i] for arm in ('recursive',*CONTROLS)}
        before = products['recursive'][i-1]
        for fork in FORKS:
            name = fork+str(i)
            after = size('fork/'+name)
            base = before
            if fork=='remove':
                base = products['recursive'][i-2] if i>1 else LENGTHS[-1]-1
            values['fork_'+fork] = useful(after,base,i+1)
            withdrawn[name] = [after,size('end/'+name)]
        tests[label] = values
    for a in ('recursive',*RIVALS):
        charge = 0 if a=='literal' else sum(practice[a][:3])
        deploy = [final(a,j)['total'] for j in range(4)]
        costs[a] = dict(train=charge,deploy=deploy,net=charge+sum(deploy),
                        counts=[final(a,j)['products'] for j in range(4)])
    last = receipt('recursive3')['total']
    tests['C_over_B'] = dict(recursive=last,B=receipt('recursive2')['total'])
    tests['transfer'] = {a:v['deploy'][2] for a,v in costs.items()}
    tests['cross'] = {a:v['deploy'][3] for a,v in costs.items()}
    tests['net'] = {a:v['net'] for a,v in costs.items()}

    books = export(doc)['paths']['recursive']
    nested = []
    for i in (1,2):
        base = 6+len(books[i-1])
        end = 6+len(books[i])
        new = books[i+1][len(books[i]):]
        used = set(bytes.fromhex(receipt('recursive'+str(i+1))['tape']))
        for j in reversed(range(len(new))):
            if end+j in used:
                used.update(new[j]['term'])
        nested.append(any(end+j in used and any(base<=x<end for x in r['term'])
                          for j,r in enumerate(new)))
    return dict(root=doc['root'],family=doc['family'],tests=tests,outcomes=outcomes,costs=costs,
                products=products,practice=practice,horizon=horizon,withdrawn=withdrawn,
                nested=nested,chain=int(all(nested) and all(outcomes['recursive'])),
                attempts=sum(len(a['questions']) for e in doc['branches']['recursive']
                             for a in e['attempts']),
                admitted=[next((a['plan'] for a in e['attempts'] if a['reason']=='admitted'),None)
                          for e in doc['branches']['recursive']],
                supplied=size('supplied'),noise=[receipt(a+'/4')['total'] for a in ('recursive','literal')],
                distinct=len(review['receipts']),uses=len(review['uses']))


def summary(rows, key, inference=True):
    n = len(rows)
    rng = np.random.default_rng(int(digest([key,'bootstrap']),16))
    weights = rng.multinomial(n,[1/n]*n,size=DRAWS) if inference else None
    tests = {}
    for label in ENDPOINTS:
        columns = ['recursive',*sorted(set(rows[0]['tests'][label])-{'recursive'})]
        data = np.array([[r['tests'][label][k] for k in columns] for r in rows],dtype=float)
        successes = label in ENDPOINTS[:2]
        def compare(totals):
            if successes:
                return (totals[...,0]-totals[...,1:].max(axis=-1))/n
            return 1-totals[...,0]/totals[...,1:].min(axis=-1)
        total = data.sum(axis=0)
        best = 1+int(np.argmax(total[1:]) if successes else np.argmin(total[1:]))
        delta = float(compare(total))
        result = dict(totals=dict(zip(columns,total.astype(int).tolist())),
                      best=columns[best],delta=round(delta,8),passed=delta>=.05)
        if inference:
            tail = .025/(len(ENDPOINTS)*len(FAMILIES))
            ci = np.quantile(compare(weights@data),[tail,1-tail]).round(8).tolist()
            result.update(interval=ci,passed=result['passed'] and ci[0]>0)
        tests[label] = result

    def totals(series):
        return list(map(sum,zip(*series)))
    def maturity(arm):
        profiles = [r['products'][arm] for r in rows]
        prev = [LENGTHS[-1]-1]*n
        result = []
        for current in zip(*profiles):
            result.append(dict(products=sum(current),better=sum(x<y for x,y in zip(current,prev)),
                               useful=sum(100*x<=95*y for x,y in zip(current,prev)),
                               worse=sum(x>y for x,y in zip(current,prev))))
            prev = current
        return result
    stages = {}
    for arm in ARMS:
        stages[arm] = dict(targets=totals(r['outcomes'][arm] for r in rows),
                           rounds=maturity(arm),practice=totals(r['practice'][arm] for r in rows),
                           horizon=totals(r['horizon'][arm] for r in rows))
    work = {a:dict(train=sum(r['costs'][a]['train'] for r in rows),
                   deploy=totals(r['costs'][a]['deploy'] for r in rows),
                   products=totals(r['costs'][a]['counts'] for r in rows))
            for a in ('recursive',*RIVALS)}
    frontier = work['recursive']['products'][:3]
    rooms = []
    for j in range(3):
        best = min(work[a]['products'][j] for a in RIVALS)
        rooms.append(round(1-n/best,8))
    chains = sum(r['chain'] for r in rows)
    gates = dict(difficulty=frontier[0]<frontier[1]<frontier[2],room=min(rooms)>.05,
                 chains=chains*2>=n)
    return dict(n=n,tests=tests,stages=stages,work=work,chains=chains,
                nested=totals(r['nested'] for r in rows),room=rooms,
                withdrawals={k:totals(r['withdrawn'][k] for r in rows) for k in rows[0]['withdrawn']},
                supplied=sum(r['supplied'] for r in rows),noise=totals(r['noise'] for r in rows),
                distinct=sum(r['distinct'] for r in rows),uses=sum(r['uses'] for r in rows),
                gates=gates,passed=all(gates.values()) and all(t['passed'] for t in tests.values()))
