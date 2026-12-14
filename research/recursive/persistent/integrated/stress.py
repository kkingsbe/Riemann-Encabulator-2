"""Post-assessment price of stopping earlier, continuing, or using one search alone."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .study import OUT, FAMILIES, store, N
from .solve import prove
from ..language.study import entries
from ..library import require, digest


def measure(job):
    methods,exam,score = job
    require(methods['root']==exam['root']==score['root'],'wrong run')
    work = {}
    for arm,cycles in [('recursive',range(1,7)),('induced',[3]),('aligned',[3])]:
        for t in cycles:
            book = methods['paths'][arm][t]
            paid = sum(score['practice'][arm][:t])
            row = [paid]
            for i,q in enumerate(exam['questions'][:4]):
                addr = str(i)+'-'+digest(book)
                cert = exam['receipts'].get(addr)
                if not cert:
                    cert = prove(q,book)
                require(cert['answer']==exam['receipts'][exam['uses']['literal/'+str(i)]]['answer'],
                        'wrong cold answer')
                row.append(cert['total'])
            if t==3 and arm=='recursive':
                require(sum(row)==score['tests']['net']['recursive'],'account drift')
            work[arm+str(t)] = row
    return dict(root=exam['root'],work=work)


def stress(out,workers):
    results = {}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for f in FAMILIES:
            jobs = zip(*(entries(out/f/(k+'.jsonl.gz'))
                         for k in ('methods','examination','scores')),strict=True)
            rows = list(pool.map(measure,jobs))
            require(len(rows)==N,'incomplete extension')
            totals = {k:list(map(sum,zip(*(r['work'][k] for r in rows)))) for k in rows[0]['work']}
            results[f] = dict(hash=digest(rows),totals=totals)
            print(f,{k:sum(v) for k,v in totals.items()},flush=True)
    return results


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUT)
    parser.add_argument('--workers',type=int,default=4)
    args = parser.parse_args()
    target = args.out/'stress.json'
    store(target,stress(args.out,args.workers),target.exists())
