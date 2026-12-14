"""Exhaustive, independent checks of both complete catalogues. Never used in search."""
from collections import Counter
import gzip
import json
from pathlib import Path

from ..economy.domain import row
from ..economy.reference import output
from ..residual.reference import candidates, screen, GROUPS
from ..scaling.policy import canonical, digest, require
from .domain import banks, restore
from .run import HERE, load, save, validate


def classify(args):
    # Full local enumeration of the update, output triples and both ends.
    defect,table = output(*args)
    code = screen(args,defect)
    if code>=16384:
        for j,group in enumerate(GROUPS):
            for event in group:
                if defect & (1<<event):
                    n = len(candidates(args,event))
                    require(n>0,'empty compact set')
                    if n<=(2 if j==0 else 4):
                        return 12000+event,defect,None
    require(bool(code)==bool(defect),'false certificate')
    return code,defect,None if defect else table


def collect(laws,pool):
    entries = []
    counts = Counter()
    for task,zs in pool.items():
        valid = 0
        for i,j in zs:
            args = row(laws,(i,j))
            require(task==args[-2:],'wrong statement')
            code,mask,witness = classify(args)
            counts.update(joins=1,valid=int(not mask),compact=int(0<code<12000),
                          paths=int(12000<=code<12010),direct_failure=int(code>=16384))
            valid += int(not mask)
            entries.append([i,j,code,mask,witness])
        counts.update(statements=1,solvable=int(valid>0))
    return dict(counts=dict(counts),digest=digest(entries)),entries


def inventory(out):
    receipt = validate(out)
    restore(out,receipt['bank'])
    laws,pools = banks()
    info,items = {},{}
    for panel,pool in pools.items():
        info[panel],items[panel] = collect(laws,pool)
        print(panel,info[panel],flush=True)
    path = out/'witnesses.json.gz'
    if path.exists():
        with gzip.open(path,'rb') as f:
            require(json.load(f)==items,'witness drift')
    else:
        with gzip.open(path,'xb') as f:
            f.write(canonical(items))
    path = out/'inventory.json'
    if path.exists():
        require(load(path)==info,'census drift')
    else:
        save(path,info)


if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path,nargs='?',default=HERE/'results')
    inventory(parser.parse_args().out)
