"""Freeze the design, close research, then independently draw problems and grade."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from secrets import token_hex
from time import perf_counter

from .engine import ARMS, CONTROLS, Investigator, LIMITS
from .field import practice
from .score import behavior, summarize, FAMILIES
from ..library import digest, require
from ..language.study import entries, stream, read, write

HERE = Path(__file__).resolve().parent
OUT = HERE/'results'
STAGES = dict(screen=8, development=24, assessment=96)


def design():
    names = ('__init__.py', 'field.py', 'calculus.py', 'engine.py', 'research.py', 'review.py',
             'score.py', 'study.py', 'PROTOCOL.md', '../engine.py', '../library.py',
             '../search.py', '../language/study.py')
    return dict(sources={name:sha256((HERE/name).read_bytes()).hexdigest() for name in names},
                arms=list(ARMS), controls=list(CONTROLS), stages=STAGES, limits=LIMITS)


def store(path, data, replay):
    if replay:
        require(read(path) == data, 'changed record '+str(path))
    else:
        write(path, data)


def signature(axioms):
    # Deduplicate even under rotations and reflections.
    return min(digest(sorted(sorted((a*x, b*y) if swap else (b*y, a*x) for x, y in r)
                                    for r in axioms))
               for a in (-1, 1) for b in (-1, 1) for swap in (False, True))


def draw(stage, key, used):
    tasks = []
    for family in FAMILIES:
        i = count = 0
        while count < STAGES[stage]:
            root = digest([stage, key, family, i])
            data = practice(root, family)
            i += 1
            sig = signature(data['axioms'])
            if sig not in used:
                used.add(sig)
                tasks.append(dict(root=root, family=family, data=data, signature=sig))
                count += 1
    return tasks


def research(job):
    task, methods = job
    logs = {}
    for arm in methods:
        agent = Investigator(task['data'], arm, task['root'])
        logs[arm] = agent.run()
    return dict(root=task['root'], arms=logs)


def publication(record):
    return dict(root=record['root'],
                arms={m:[e['paper'] for e in history if e['paper']]
                      for m, history in record['arms'].items()},
                behavior=behavior(record['arms']['auto']) if 'auto' in record['arms'] else None)


def review(job):
    from .review import examination, Examiner
    task, publication, key = job
    root = task['root']
    require(publication['root'] == root, 'mismatched theory')
    inputs = examination(digest([key, root]))
    examiner = Examiner(task['data']['axioms'], inputs)
    return dict(root=root, family=task['family'], tasks=inputs, room=examiner.room,
                behavior=publication['behavior'],
                arms={m:examiner.grade(papers) for m, papers in publication['arms'].items()})


def batches(fn, jobs, workers):
    if workers == 1:
        yield from map(fn, jobs)
    else:
        with ProcessPoolExecutor(workers) as pool:
            yield from pool.map(fn, jobs)


def check_lock(out):
    require(read(out/'lock.json') == design(), 'design drift')


def stage(out, name, workers, replay):
    check_lock(out)
    used = set()
    for earlier in STAGES:
        if earlier == name:
            break
        require(read(out/earlier/'summary.json')['passed'], 'earlier gate failed')
        used.update(t['signature'] for t in read(out/earlier/'theories.json'))
    folder = out/name
    if not replay:
        folder.mkdir()
    first = folder/'research-key.json'
    key = read(first)['key'] if replay else ('questions-v1' if name == 'screen' else token_hex(32))
    store(first, dict(key=key, design=digest(design())), replay)
    tasks = draw(name, key, used)
    store(folder/'theories.json', tasks, replay)
    methods = CONTROLS if name == 'screen' else ARMS
    start = perf_counter()
    exported = []

    def log():
        for i, rec in enumerate(batches(research, [(t, methods) for t in tasks], workers), 1):
            exported.append(publication(rec))
            if i % 24 == 0 or i == len(tasks):
                print(name, 'research', i, '/', len(tasks), flush=True)
            yield rec

    archive = stream(folder/'journal.jsonl.gz', log(), replay)
    sealed = dict(journal=archive, outputs=digest(exported), design=digest(design()))
    store(folder/'publications.json', exported, replay)
    store(folder/'seal.json', sealed, replay)
    check_lock(out)
    # The practice workers have exited. Only inert proofs go to the examiner.
    # The first draw of an unseen task key happens after this seal.
    mark = perf_counter()
    last = folder/'examination-key.json'
    exam = read(last)['key'] if replay else ('exam-v1' if name == 'screen' else token_hex(32))
    store(last, dict(key=exam, seal=digest(sealed)), replay)
    submitted = read(folder/'publications.json')
    require(digest(submitted) == sealed['outputs'], 'paper drift')
    rows = list(batches(review, [(t, p, exam) for t, p in zip(tasks, submitted, strict=True)], workers))
    check_lock(out)
    checksum = stream(folder/'exam.jsonl.gz', rows, replay)
    summary = summarize(rows, name)
    summary.update(exam=checksum, seal=digest(sealed))
    store(folder/'summary.json', summary, replay)
    if not replay:
        write(folder/'timing.json', dict(workers=workers, research_seconds=mark-start,
                                         review_seconds=perf_counter()-mark))
    for family in FAMILIES:
        result = summary[family]
        print(name, family, result, flush=True)
    return summary['passed']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['run', 'lock', 'replay', *STAGES])
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--workers', type=int, default=3)
    args = parser.parse_args()
    if args.action in ('run', 'lock'):
        args.out.mkdir(parents=True, exist_ok=True)
        write(args.out/'lock.json', design())
        print('Locked', digest(design()), flush=True)
    check_lock(args.out)
    for name in STAGES:
        if args.action in ('run', 'replay', name):
            if not stage(args.out, name, args.workers, args.action == 'replay'):
                print('Gate closed at', name, flush=True)
                break


if __name__ == '__main__':
    main()
