"""Preflight, development, frozen assessment, uniform stress and replay."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from secrets import token_hex
from time import perf_counter

from .problem import workload, N, QUESTIONS, COST_LIMIT
from .trial import run, CONTROLS, ARMS
from .score import score, opportunity
from ..language.study import stream, entries, read, write
from ..library import require, digest

HERE = Path(__file__).resolve().parent
OUT = HERE/'results'
STAGES = dict(preflight=3, development=8, assessment=24, uniform=8)
ORDERS = ('mixed', 'grouped')


def design():
    files = ['__init__.py', 'problem.py', 'solver.py', 'verifier.py', 'trial.py', 'score.py',
             'study.py', 'PROTOCOL.md', '../library.py', '../language/study.py',
             '../implications/tasks.py', '../implications/policy.py', '../implications/learn.py',
             '../envelopes/core.py']
    return dict(sources={s:sha256((HERE/s).read_bytes()).hexdigest() for s in files},
                cases=STAGES, n=N, length=QUESTIONS, cap=COST_LIMIT, arms=list(ARMS))


def store(path, obj, replay):
    if replay:
        require(digest(read(path)) == digest(obj), 'different '+str(path))
    else:
        write(path, obj)


def draws(key, stage, seen):
    generated = []
    i = 0
    while len(generated) < STAGES[stage]:
        root = digest([key, i])
        i += 1
        case = workload(root, 'uniform' if stage == 'uniform' else 'recurring')
        if case['shape'] in seen:
            continue
        seen.add(case['shape'])
        generated.append(case)
    return generated


def worker(args):
    case, order, arms = args
    a, b = run(case, order, arms)
    return a, dict(order=order, root=case['root'], arms=b)


def stage_run(out, name, replay, workers):
    used = set()
    for earlier in STAGES:
        if earlier == name:
            break
        require(read(out/earlier/'summary.json')['passed'], 'earlier stage failed')
        used.update(r['shape'] for r in read(out/earlier/'networks.json'))
    path = out/name
    if not replay:
        path.mkdir()
    key = read(path/'key.json')['key'] if replay else (
        'public-frontier-controls-v1' if name == 'preflight' else token_hex(32))
    store(path/'key.json', dict(key=key, design=digest(design())), replay)
    cases = draws(key, name, used)
    store(path/'networks.json', cases, replay)
    arms = CONTROLS if name == 'preflight' else tuple(ARMS)
    jobs = [(case, order, arms) for i, case in enumerate(cases)
            for order in (ORDERS if i % 2 == 0 else ORDERS[::-1])]
    start = perf_counter()
    if workers == 1:
        records = []
        for i, job in enumerate(jobs):
            records.append(worker(job))
            if (i+1) % 8 == 0:
                print(name, i+1, '/', len(jobs), 'paired workloads', flush=True)
    else:
        with ProcessPoolExecutor(workers) as pool:
            records = list(pool.map(worker, jobs))
    rows, times = zip(*records)
    checksum = stream(path/'receipts.jsonl.gz', rows, replay)
    if replay:
        clocks = read(path/'time.json')
        require(clocks['stream'] == checksum, 'timing mismatch')
        times = clocks['records']
    else:
        clocks = dict(stream=checksum, records=list(times), seconds=perf_counter()-start)
        write(path/'time.json', clocks)
    if name == 'preflight':
        report = {o:opportunity([r for r in rows if r['order'] == o]) for o in ORDERS}
        report['passed'] = all(x['passed'] for x in report.values())
    else:
        report = score(rows, times)
    report.update(stream=checksum, timings=digest(clocks))
    store(path/'summary.json', report, replay)
    for o in ORDERS:
        r = report[o]
        if name == 'preflight':
            print(name, o, min(v['optimistic_saving'] for v in r['controls'].values()), flush=True)
        else:
            print(name, o, r['checks'], [(k, r[k]['leader'], round(100*r[k]['saving'], 2))
                                         for k in ('work', 'wall', 'cpu', 'waiver')],
                  'net from', r['sustained_from'], flush=True)
    return report['passed']


def main():
    p = argparse.ArgumentParser()
    p.add_argument('action', choices=['run', 'replay', 'lock', *STAGES])
    p.add_argument('--out', type=Path, default=OUT)
    p.add_argument('--workers', type=int, default=1)
    args = p.parse_args()
    out, action = args.out, args.action
    require(args.workers == 1 or action == 'replay', 'use serial execution for new measurements')
    if action in ('run', 'lock'):
        out.mkdir(parents=True, exist_ok=True)
        write(out/'lock.json', design())
        print('Locked', digest(design()), flush=True)
    require(design() == read(out/'lock.json'), 'design changed')
    for name in STAGES:
        if action in ('run', 'replay', name):
            ok = stage_run(out, name, action == 'replay', args.workers)
            if name != 'uniform' and not ok:
                print('Gate closed', name, flush=True)
                break


if __name__ == '__main__':
    main()
