"""Fixed design, independent draws, graph-only fitting and exact archive replay."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from secrets import token_hex
from time import perf_counter, process_time

from .domains import GRAPH, TRAIN, LEVELS, sample
from .learn import FIXED, learn, deploy
from .native import HERE, Lab, laboratory
from .score import summarize, verdict
from ..language.study import stream, read, write
from ..library import digest, require

OUT = HERE/'results'
SIZES = dict(screen=256, training=512, development=320, assessment=1024)


def design():
    files = ('PROTOCOL.md', '__init__.py', 'domains.py', 'native.py', 'split.cpp', 'review.cpp',
             'learn.py', 'score.py', 'study.py', '../library.py', '../language/study.py')
    return dict(sources={name:sha256((HERE/name).read_bytes()).hexdigest() for name in files},
                sizes=SIZES, fixed=FIXED)


def store(path, data, replay):
    if replay:
        require(read(path) == data, 'record mismatch '+str(path))
    else:
        write(path, data)


def key_for(path, previous, replay):
    key = read(path)['key'] if replay else token_hex(24)
    store(path, dict(key=key, previous=digest(previous)), replay)
    return key


def solve(pool, lab, questions, programs, workers):
    def job(chunk):
        worker = Lab(lab.binaries)
        with worker.measure('batch'):
            rows = worker.prove(chunk, programs)
        return rows, worker.times
    block = max(1, (len(questions)+workers*2-1)//(workers*2))
    chunks = [questions[i:i+block] for i in range(0,len(questions),block)]
    results = []
    for rows, times in pool.map(job, chunks):
        results.extend(rows)
        for k, t in times.items():
            lab.times[k] += t
    return results


def train(out, key, used, experiment, replay):
    source = sample(key, GRAPH, TRAIN, SIZES['training'], used, training=True)
    hashes = {'source':stream(out/'source.jsonl.gz',source,replay)}
    burden = []
    def measure(population):
        programs = {str(j):w for j,w in enumerate(population)}
        rows = experiment(source, programs)
        name = 'generation-%02d'%len(burden)
        hashes[name] = stream(out/(name+'.jsonl.gz'),rows,replay)
        costs = [[r['claims'][k]['cost'] for r in rows] for k in programs]
        burden.append(dict(proofs=len(rows)*len(programs), nodes=sum(map(sum,costs))))
        return costs
    history = list(learn(len(source), measure, digest([key,'mutations'])))
    hashes['lineage'] = stream(out/'lineage.jsonl.gz',history,replay)
    program = history[-1]['winner']
    require(deploy(program) not in FIXED.values(), 'no new method')
    store(out/'method.json', program, replay)
    return dict(method=program['id'], hashes=hashes, burden=burden,
                proofs=sum(b['proofs'] for b in burden), nodes=sum(b['nodes'] for b in burden))


def test(out, name, key, used, experiment, method, replay):
    programs = FIXED.copy()
    if name != 'screen':
        programs['learned'] = deploy(method)
    groups, hashes = {}, {}
    for domain, levels in LEVELS.items():
        groups[domain] = []
        for i, spec in enumerate(levels,1):
            label = domain+'-'+str(i)
            batch = sample(key,domain,spec,SIZES[name],used)
            rows = experiment(batch,programs)
            records = (dict(**q, claims=r['claims']) for q,r in zip(batch,rows))
            hashes[label] = stream(out/(label+'.jsonl.gz'),records,replay)
            seed = digest([key,label,'bootstrap']) if name == 'assessment' else None
            summary = summarize(rows,seed)
            groups[domain].append(summary)
            print(label, summary['control'], 'room', summary['room'],
                  'saving', summary.get('saving'), summary.get('interval'), flush=True)
    return dict(**verdict(groups,name), hashes=hashes, method=method['id'] if method else None)


def run(out, replay, workers):
    require(1 <= workers <= 32, 'worker limit')
    if not replay:
        out.mkdir(parents=True,exist_ok=True)
    lock = design()
    store(out/'lock.json',lock,replay)
    used, last, closed = set(), lock, None
    start, cpu = perf_counter(), process_time()
    with laboratory() as lab, ThreadPoolExecutor(max_workers=workers) as pool:
        def experiment(batch, programs):
            return solve(pool,lab,batch,programs,workers)
        for name in SIZES:
            require(design() == read(out/'lock.json') == lock, 'design drift')
            folder = out/name
            if not replay:
                folder.mkdir()
            program = None
            if name in ('development','assessment'):
                program = read(out/'training'/'method.json')
                require(program['id'] == closed, 'changed after training')
                deploy(program)
            key = key_for(folder/'draw.json',last,replay)
            print(name,flush=True)
            with lab.measure(name):
                if name == 'training':
                    result = train(folder, key, used, experiment, replay)
                    closed = result['method']
                else:
                    result = test(folder, name, key, used, experiment, program, replay)
            require(design() == lock, 'changed during run')
            store(folder/'summary.json',result,replay)
            last = dict(stage=name, draw=read(folder/'draw.json'), result=digest(result))
            print(lab.receipts[name], result.get('checks',closed),flush=True)
            if not result.get('passed',True):
                break
    receipt = dict(last=last, problems=len(used), passed=name=='assessment' and result['passed'])
    store(out/'decision.json',receipt,replay)
    if not replay:
        write(out/'timing.json', dict(wall=perf_counter()-start, python_cpu=process_time()-cpu,
                                      workers=workers, stages=lab.receipts))
    print(receipt,flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['run','replay'])
    parser.add_argument('--out',type=Path,default=OUT)
    parser.add_argument('--workers',type=int,default=4)
    args = parser.parse_args()
    run(args.out,args.mode=='replay',args.workers)
