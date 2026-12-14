"""Post-run stress test of 8H's finite guard limits. Never feed outcomes to the solver."""
import gzip
import json
from pathlib import Path

from ..economy.domain import row
from ..economy.reference import left_words, right_words
from ..residual.bound import least, missed
from ..residual.reference import candidates, GROUPS
from ..scaling.policy import digest, require
from .domain import banks
from .run import HERE, load, save, validate


def derive(out):
    validate(out)
    laws,_ = banks()
    with gzip.open(out/'witnesses.json.gz') as f:
        entries = json.load(f)['eleven']
    require(digest(entries)==load(out/'inventory.json')['eleven']['digest'],'census changed')
    obligations,examples = [],[]
    for a,b,code,mask,_ in entries:
        if not mask or code<12000:
            continue
        args = row(laws,(a,b))
        clauses = []
        for j,group in enumerate(GROUPS):
            for e in group:
                if mask & (1<<e):
                    words = candidates(args,e)
                    clauses.append((j,len(words),e))
                    if code>=16384:
                        p,f,q,g,r,t = args
                        require(left_words(p,f,q,e).isdisjoint(right_words(q,g)[e]), 'false miss')
                        examples.append(dict(indices=[a,b],rules=[r,laws[a][3],t],event=e,words=words))
        obligations.append((a,b,clauses))
    limits,proof = least(obligations)
    return dict(residual=len(obligations),minimum=limits,forcing=proof,
                fixed_misses=missed(obligations,[2,4,4,4]),
                previous_misses=missed(obligations,[2,2,3,0]),examples=examples)


if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path,nargs='?',default=HERE/'results')
    result = derive(dest := parser.parse_args().out)
    path = dest/'counterexamples.json'
    if path.exists():
        require(load(path)==result,'synthesis drift')
    else:
        save(path,result)
    print({k:v for k,v in result.items() if k!='examples'})
