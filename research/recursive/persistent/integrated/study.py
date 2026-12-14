"""Seal all arms and rebuilt descendants before drawing either examination."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from secrets import token_hex
from time import perf_counter, process_time

from .engine import ARMS
from .calculus import BUDGET
from .problems import FAMILIES
from .score import paired, summary, ENDPOINTS
from .trial import train, export, examine
from ..language.study import stream, entries, read, write
from ..library import require, digest

HERE = Path(__file__).resolve().parent
OUT = HERE/'results'
N = 160


def design():
    names = ('PROTOCOL.md','__init__.py','engine.py','induction.py','invent.py','problems.py',
             'calculus.py','examiner.py','trial.py','solve.py','score.py','study.py',
             '../library.py','../engine.py','../language/study.py')
    return dict(sources={f:sha256((HERE/f).read_bytes()).hexdigest() for f in names},
                runs=N,arms=list(ARMS),budget=BUDGET,endpoints=list(ENDPOINTS))


def store(path, value, replay):
    if replay:
        require(read(path)==value,'changed record '+str(path))
    else:
        write(path,value)


def key(out, filename, parent, replay):
    path = out/(filename+'.json')
    seed = read(path)['key'] if replay else token_hex(24)
    store(path,dict(key=seed,after=digest(parent)),replay)
    return seed


def roots(seed,family):
    for i in range(N):
        yield digest([seed,family,i]),family


def monitor(iterable, name, totals, seen):
    for j,(doc,elapsed) in enumerate(iterable,1):
        totals[name] = totals.get(name,0)+elapsed
        words = doc['words'] if 'words' in doc else [q['word'] for q in doc['questions']]
        # All splits are disjoint at the complete-word level. They share subwords.
        for w in words:
            sig = digest(w)
            require(sig not in seen,'duplicate word')
            seen.add(sig)
        if j%40==0:
            print(name,j,flush=True)
        yield doc


def study(out, workers, replay=False):
    if not replay:
        out.mkdir(parents=True,exist_ok=True)
    require(1<=workers<=24,'invalid worker count')
    t0,cpu = perf_counter(),process_time()
    lock = design()
    store(out/'lock.json',lock,replay)
    seed = key(out,'training-key',lock,replay)
    unique, time, seals, results = set(), {}, {}, {}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for family in FAMILIES:
            path = out/family
            if not replay:
                path.mkdir()
            jobs = pool.map(train,roots(seed,family))
            work = path/'training.jsonl.gz'
            train_hash = stream(work,monitor(jobs,family+' research',time,unique),replay)
            archive = stream(path/'methods.jsonl.gz',map(export,entries(work)),replay)
            seals[family] = dict(history=train_hash,programs=archive)
        seal = dict(source=digest(lock),key=seed,arms=seals)
        store(out/'seal.json',seal,replay)
        require(design()==lock,'source drift during practice')
        keys = {f:key(out/f,'test-key',seal,replay) for f in FAMILIES}
        require(len({seed,*keys.values()})==3,'key reuse')
        for family in FAMILIES:
            path = out/family
            methods = entries(path/'methods.jsonl.gz')
            jobs = pool.map(examine,((m,keys[family]) for m in methods))
            evidence = path/'examination.jsonl.gz'
            checked = stream(evidence,monitor(jobs,family+' examination',time,unique),replay)
            rows = [paired(a,b) for a,b in zip(entries(path/'training.jsonl.gz'),entries(evidence),strict=True)]
            require(len(rows)==N,'trial count')
            scores = stream(path/'scores.jsonl.gz',rows,replay)
            result = summary(rows,keys[family])
            store(path/'summary.json',result,replay)
            print(family,[(k,t['best'],t['delta'],t['interval'],t['passed'])
                          for k,t in result['tests'].items()],result['gates'],flush=True)
            results[family] = dict(evidence=checked,scores=scores,result=digest(result),
                                   passed=result['passed'])
    require(design()==lock,'source drift during assessment')
    decision = dict(seal=digest(seal),families=results,words=len(unique),
                    passed=all(r['passed'] for r in results.values()))
    store(out/'decision.json',decision,replay)
    if not replay:
        write(out/'timing.json',dict(workers=workers,wall=perf_counter()-t0,
                                     controller_cpu=process_time()-cpu,worker_cpu=time))
    print(decision,flush=True)


if __name__=='__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('run','replay'))
    p.add_argument('--out',type=Path,default=OUT)
    p.add_argument('--workers',type=int,default=4)
    args = p.parse_args()
    study(args.out,args.workers,args.mode=='replay')
