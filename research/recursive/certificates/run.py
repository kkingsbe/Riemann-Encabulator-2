"""Lock, construct a fresh registry, then draw a seed and run paired trials."""
import argparse
from contextlib import ExitStack
import gzip
from hashlib import sha256
from pathlib import Path
import platform
import secrets
import time

import numpy as np

from ..codes.truth import verify
from ..residual.run import load, save, stream
from ..scaling.policy import canonical, digest, require
from .domain import banks, build, restore
from .experiment import N, score, summary, trial
from .native import HERE, library


def sources():
    inputs = ['__init__.py','PROTOCOL.md','graph.py','domain.py','experiment.py',
              'verify.cpp','native.py','run.py','pilot.py','pilot.json',
              '../residual/development.py','../residual/paths.cpp','../residual/native.py',
              '../residual/run.py','../economy/engine.cpp','../economy/native.py',
              '../economy/domain.py','../economy/results/transfer.json',
              '../selection/domain.py','../selection/results/transfer.json',
              '../selection/results/test.json','../selection/run.py','../selection/native.py',
              '../scaling/policy.py','../codes/truth.py']
    return {p:sha256((HERE/p).read_bytes()).hexdigest() for p in inputs}


def lock(out):
    out.mkdir(exist_ok=True,parents=True)
    require(not any(out.iterdir()),'destination not empty')
    design = sources()
    save(out/'lock.json',design)
    banks()
    verify.cache_clear()
    start,cpu = time.perf_counter_ns(),time.process_time_ns()
    bank = build(out)
    receipt = dict(design=digest(design),bank=bank,build_ns=time.perf_counter_ns()-start,
                   cpu_ns=time.process_time_ns()-cpu)
    require(sources()==design and bank==load(HERE/'pilot.json')['bank'],'bank or source drift')
    save(out/'registry.json',receipt)
    print('Sealed',receipt,flush=True)


def validate(out,finished=True):
    receipt = load(out/'registry.json')
    require(load(out/'lock.json')==sources() and digest(sources())==receipt['design'],'source drift')
    if not finished:
        return receipt
    meta = load(out/'test.json')
    ticket = load(out/'seed.json')
    require(ticket==dict(registry=digest(receipt),seed=meta['seed'])
            and meta['registry']==digest(receipt),'unbound seed')
    for tag in ('trials','times'):
        h = sha256()
        with gzip.open(out/(tag+'.jsonl.gz')) as f:
            for block in iter(lambda:f.read(1<<20),b''):
                h.update(block)
        require(h.hexdigest()==meta[tag],tag+' digest')
    return receipt


def run(out,replay=False):
    receipt = validate(out,replay)
    bank = receipt['bank']
    restore(out,bank)
    seal = digest(receipt)
    if replay:
        recorded = load(out/'test.json')
        seed = recorded['seed']
    else:
        seed = secrets.token_hex(16)
        save(out/'seed.json',dict(registry=seal,seed=seed))
    library()
    records = []
    hashes = {k:sha256() for k in ('trials','times')}
    start,cpu = time.perf_counter(),time.process_time()
    spec = out/'parents.bin',bank['projection']
    with ExitStack() as stack:
        if replay:
            stamps = stream(out,'times')
        else:
            files = {k:stack.enter_context(gzip.open(out/(k+'.jsonl.gz'),'xb',compresslevel=3))
                     for k in hashes}
        for i in range(N):
            raw,clocks = trial(i,seed,spec)
            if replay:
                clocks = next(stamps)['times']
            for k,value in [('trials',raw),('times',dict(i=i,times=clocks))]:
                line = canonical(value)
                hashes[k].update(line)
                if not replay:
                    files[k].write(line)
            records.append({p:score(z,clocks[p]) for p,z in raw['panels'].items()})
            if (i+1)%32==0:
                print('Trial',i+1,'of',N,round(time.perf_counter()-start,1),'s',flush=True)
        if replay:
            require(next(stamps,None) is None,'extra clocks')
    report = summary(records,receipt['build_ns'])
    meta = dict(seed=seed,registry=seal,wall=time.perf_counter()-start,cpu=time.process_time()-cpu,
                system=platform.platform(),python=platform.python_version(),numpy=np.__version__,
                **{k:h.hexdigest() for k,h in hashes.items()})
    require(digest(sources())==receipt['design'],'changed source')
    if replay:
        require(all(meta[k]==recorded[k] for k in hashes),'changed decisions, work or clock records')
        require(report==load(out/'summary.json'),'summary drift')
    else:
        save(out/'test.json',meta)
        save(out/'summary.json',report)
    print('PASS',meta,flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('lock','test','replay'))
    parser.add_argument('out',type=Path,nargs='?',default=HERE/'results')
    args = parser.parse_args()
    if args.stage=='lock':
        lock(args.out)
    else:
        run(args.out,args.stage=='replay')
