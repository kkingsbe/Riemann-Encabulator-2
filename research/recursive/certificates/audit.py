"""Match every archived visit against full truth tables and reconstruct proof charges."""
from collections import Counter
from functools import lru_cache
import gzip
import json
from pathlib import Path

from ..economy.domain import row
from ..economy.reference import first
from ..residual.development import sweeps
from ..scaling.policy import digest, key, require
from .domain import banks, restore
from .experiment import N, WAVES, decisions, score, summary
from .native import ARMS, FIELDS, PROOF
from .run import HERE, load, save, stream, validate


def root_cost(k):
    return 6+(4<<k)*(k+6)


@lru_cache(None)
def extra_shape(args,defect):
    # Direct exits at the first dead end. The identity-only substitution
    # still finishes the other shape checks on an unsuccessful survivor.
    if not defect & 768:
        return 0
    p,f,q,g = args[:4]
    _,center = first(p,f,q)
    h = bytes(g>>x & 1 for x in center.tolist())
    n = len(h)
    extra = 0
    if defect & 256:
        for x in range(n//2):
            extra += 2
            if h[x]!=h[x+n//2]:
                break
    seen = set()
    for x in range(4*n):
        seen.add(tuple(h[x>>j & (n-1)] for j in range(3)))
        extra += 3
        if len(seen)==8:
            break
    return extra


class Meter:
    """Independent suffix costs. State persists only between this arm's sweeps."""
    def __init__(self,laws):
        self.laws = laws
        self.valid = set()
        self.sources = set()
        self.fresh = self.reuse = self.saved = self.uses = self.hits = self.extra = 0

    def add(self,z,mask):
        self.uses += 1
        self.fresh += 19
        self.reuse += 19
        for i in z:
            price = root_cost(self.laws[i][0])
            self.fresh += price
            if i not in self.valid:
                self.valid.add(i)
                self.reuse += price+1
        args = row(self.laws,z)
        if mask:
            self.extra += extra_shape(args,mask)
            return
        self.hits += 1
        k = args[0]+args[2]-1
        self.saved += 1+24*(1<<k)
        if args[4] not in self.sources:
            self.sources.add(args[4])
            self.saved += (k+1)*(4<<k)

    def check(self,arm,values,base):
        enabled = arm in PROOF
        fresh = arm=='fresh'
        active = enabled and arm!='removed'
        amount = self.fresh if fresh else self.reuse
        require(values['built']==self.uses and values['uses']==(self.uses if enabled else 0),
                'verification count')
        admitted = 2*self.uses if fresh else len(self.valid)
        require(values['admitted']==(admitted if enabled else 0)
                and values['proof']==(amount if enabled else 0),'registry charge')
        require(values['inherited']==(self.hits if active else 0) and
                values['full']==(0 if active else self.hits),'application count')
        if enabled:
            load_units = len(self.laws)*(8 if fresh else 9)
            delta = amount+load_units+(self.extra-self.saved if active else 0)
            require(values['work']==base+delta,'proof work delta')


def audit_panel(name,block,times,seed,truth,usage,counts):
    laws,pools = banks()
    batches = sweeps(pools[name],None,seed,WAVES)
    require(block['n']==len(pools[name]) and block['tasks']==digest(batches),'presentation')
    log = decisions(block)
    normal,memo = Meter(laws),Meter(laws)
    seen = set()
    pos = visits = hits = 0
    arms = block['arms']
    for w,batch in enumerate(batches):
        for pair,choices in batch:
            for j,z in enumerate(choices):
                code,mask = truth[z]
                require(log[pos+j]==code,'certificate or direct answer')
                visits += 1
                unseen = z not in seen
                seen.add(z)
                if not code or code>=16384:
                    normal.add(z,mask)
                    if unseen:
                        memo.add(z,mask)
                    if not code:
                        usage[z] += 1
                        hits += 1
                        require(all(int(x)==-2 for x in log[pos+j+1:pos+len(choices)]),'continued past hit')
                        break
            pos += len(choices)
        for a in ARMS:
            use_memo = a in ('memo','combined')
            values = dict(zip(FIELDS[:-1],arms[a]['counts'][w],strict=True))
            require(values['entries']==(len(seen) if use_memo else 0)
                    and values['cache_hits']==(visits-len(seen) if use_memo else 0),'cache accounting')
            require(arms[a]['load']==(8*len(laws) if a in PROOF else 0),'input charge')
            baseline = arms['memo' if use_memo else 'direct']['counts'][w][0]
            (memo if use_memo else normal).check(a,values,baseline)
    require(pos==len(log) and normal.hits==hits,'trace truncation')
    counts.update(visits=visits,hits=hits,proof_applications=normal.uses,
                  screened=visits-normal.uses,root_checks=len(normal.valid),
                  update_work_avoided=normal.saved,extra_shape=normal.extra,
                  hits_after_memo=memo.hits)
    return score(block,times)


def audit(out):
    receipt = validate(out)
    restore(out,receipt['bank'])
    seed = load(out/'test.json')['seed']
    inv = load(out/'inventory.json')
    with gzip.open(out/'witnesses.json.gz') as f:
        evidence = json.load(f)
    truth,counts,usage = {},{},{}
    for p,entries in evidence.items():
        require(digest(entries)==inv[p]['digest'],'inventory drift')
        truth[p] = {(a,b):(code,mask) for a,b,code,mask,table in entries}
        require(all(bool(code)==bool(mask)==(table is None) for a,b,code,mask,table in entries),
                'unproved acceptance')
        counts[p],usage[p] = Counter(),Counter()
    reports = []
    for record,stamps in zip(stream(out,'trials'),stream(out,'times'),strict=True):
        i = record['i']
        reports.append({p:audit_panel(p,record['panels'][p],stamps['times'][p],key(seed,i,p),
                                      truth[p],usage[p],counts[p]) for p in truth})
        if (i+1)%64==0:
            print('Audited',i+1,flush=True)
    require(len(reports)==N and summary(reports,receipt['build_ns'])==load(out/'summary.json'),
            'score reconstruction')
    return dict(counts=counts,children={p:[[a,b,v] for (a,b),v in sorted(c.items())]
                                      for p,c in usage.items()})


if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path,nargs='?',default=HERE/'results')
    result = audit(dest := parser.parse_args().out)
    path = dest/'audit.json'
    if path.exists():
        require(load(path)==result,'audit drift')
    else:
        save(path,result)
    print('PASS',result['counts'])
