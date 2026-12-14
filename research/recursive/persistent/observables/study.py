"""Sealed discovery and evaluation of proof-carrying coordinate systems."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from time import process_time_ns

from ..language.study import entries, read, stream, write
from ..library import digest, encode, require
from .core import Meter
from .engine import ARMS, HERE, experiment, learn, sources
from .structural import witness
from .tasks import flows, matrices, tandem

OUT = HERE/'results'
TASKS = dict(matrices=matrices, flows=flows, tandem=tandem)
COUNTS = dict(development=6, assessment=24)
BUDGET = 1_300_000


def design():
    files = sources()
    for name in ('PROTOCOL.md', 'study.py', 'tasks.py', 'structural.py', '../language/study.py'):
        files[name] = sha256((HERE/name).read_bytes()).hexdigest()
    return dict(sources=files, counts=COUNTS, modes=list(ARMS), budget=BUDGET)


def labels(stage, draw):
    for i in range(COUNTS[stage]):
        for kind in TASKS:
            if kind == 'tandem':
                n = 4 if stage == 'development' else 4+i % 2
            else:
                n = 5+i % 2 if stage == 'development' else 6+i % 3
            yield dict(kind=kind, size=n, index=i, root=digest([stage, draw, i, kind]))


def calibrate(label):
    problem = TASKS[label['kind']](label['root'], label['size'])
    meter = Meter(BUDGET)
    archive = learn(problem, 'full', meter).export()
    return dict(**label, learned=archive, work=meter.work)


def run_case(args):
    label, draw = args
    kind = label['kind']
    calibration = label['learned']['root']
    question = TASKS[kind](label['root'], label['size'], digest([draw, label['root']]))
    require(question != calibration, 'repeated calibration task')
    results, cpu = {}, {}
    for mode in ARMS:
        if mode == 'recover' and kind != 'tandem':
            continue
        t = process_time_ns()
        row = experiment(calibration, question, mode, BUDGET)
        cpu[mode] = process_time_ns()-t
        if mode in ('full', 'flat'):
            require(encode(row['learned']) == encode(label['learned']) and
                    row['learning'] == label['work'], 'library drift')
        prior = row.pop('learned', None)
        if prior is not None:
            row['archive_hash'] = digest(prior)
            row['levels'] = len(prior['links'])
        results[mode] = row
    return dict(root=label['root'], kind=kind, question=question, results=results), cpu


def summarize(path, stage):
    report = {}
    for case in entries(path):
        kind = case['kind']
        row = report.setdefault(kind, dict(runs=0, direct=0, reduced_controls=0, nested=0,
                                            checked=0, modes={}))
        row['runs'] += 1
        proved = set()
        for name, result in case['results'].items():
            stats = row['modes'].setdefault(name, Counter())
            stats[result['status']] += 1
            stats['work'] += result['work']
            if result['status'] == 'proved':
                proved.add(name)
        row['direct'] += int(bool(proved.intersection(('raw', 'ordered', 'peel'))))
        row['reduced_controls'] += int(bool(proved.intersection(('one', 'cold', 'recover', 'flat'))))
        full = case['results']['full']
        if 'full' in proved and not full.get('fallback') and full['levels'] > 0:
            row['checked'] += 1
            row['nested'] += int(full['levels'] >= 2)
    require(set(report) == set(TASKS), 'missing workload')
    for name, r in report.items():
        n = r['runs']
        require(n == COUNTS[stage], 'incorrect sample size')
        r['passed'] = 4*r['checked'] >= 3*n and 5*(r['checked']-r['direct']) >= n
        if name == 'tandem':
            r['passed'] &= 4*r['nested'] >= 3*n and 5*(r['checked']-r['reduced_controls']) >= n
    return dict(workloads=report, passed=all(r['passed'] for r in report.values()))


def draw(path, parent, replay):
    if not replay:
        import secrets
        write(path, dict(parent=parent, seed=secrets.token_hex(16)))
    obj = read(path)
    require(obj['parent'] == parent, 'unbound randomness')
    return obj


def save(path, data, replay):
    if replay:
        require(path.read_bytes() == encode(data), 'result drift')
    else:
        write(path, data)


def run_stage(path, stage, parent, replay, workers):
    if not replay:
        path.mkdir()
    initial = draw(path/'seed.json', parent, replay)
    stats = {k: Counter() for k in TASKS}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        records = pool.map(calibrate, labels(stage, initial))
        seal = stream(path/'libraries.jsonl.gz', records, replay)
        print(stage, 'libraries sealed', seal, flush=True)
        challenge = draw(path/'challenge.json', seal, replay)
        jobs = ((r, challenge) for r in entries(path/'libraries.jsonl.gz'))

        def measured():
            for item, cpu in pool.map(run_case, jobs):
                stats[item['kind']].update(cpu)
                yield item

        raw = stream(path/'proofs.jsonl.gz', measured(), replay)
    result = dict(initial=digest(initial), challenge=digest(challenge), proofs=raw,
                  **summarize(path/'proofs.jsonl.gz', stage))
    if result['passed']:
        result['nested_example'] = witness(path, BUDGET)
    save(path/'summary.json', result, replay)
    if not replay:
        write(path/'cpu_ns.json', stats)
    print(stage, {k: (v['checked'], v['direct'], v['nested'], v['passed'])
                  for k, v in result['workloads'].items()}, flush=True)
    return result


def main(action, out, workers):
    if action == 'lock':
        out.mkdir(exist_ok=True, parents=True)
        write(out/'lock.json', design())
        print('Protocol', digest(design()))
        return
    require(read(out/'lock.json') == design(), 'changed experiment')
    parent = digest(design())
    for stage in COUNTS:
        result = run_stage(out/stage, stage, parent, action == 'replay', workers)
        parent = digest(result)
        if not result['passed']:
            if stage == 'development':
                require(not (out/'assessment').exists(), 'unexpected assessment')
            break
    save(out/'decision.json', dict(stage=stage, numerical_gates=result['passed'],
                                   summary=parent), action == 'replay')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['lock', 'pilot', 'replay'])
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--workers', type=int, default=4)
    a = parser.parse_args()
    main(a.action, a.out, a.workers)
