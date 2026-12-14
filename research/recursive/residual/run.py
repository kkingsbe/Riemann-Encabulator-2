"""Seal the design, train, then draw a separate test seed. Never overwrite evidence."""
import argparse
from hashlib import sha256
import gzip
import json
from pathlib import Path
import platform
import secrets
import time

import numpy as np

from .experiment import N, export, scores, summary, test
from .native import HERE, library
from .experiment import train
from .domain import generate, lemmas
from ..scaling.policy import canonical, digest, require


def sources():
    paths = ['__init__.py', 'PROTOCOL.md', 'domain.py', 'paths.cpp', '../economy/engine.cpp', '../economy/native.py',
             '../economy/experiment.py', '../economy/domain.py', 'native.py', 'run.py',
             'experiment.py', 'pilot.py', 'pilot.json', 'reuse.json', 'long.json', 'opportunity.py',
             'opportunity.json', 'development.py', 'ledger.py', 'history.jsonl.gz',
             '../selection/run.py', '../selection/native.py',
             '../selection/experiment.py', '../selection/domain.py','../selection/reference.py',
             '../selection/results/test.json','../selection/results/transfer.json',
             '../economy/results/transfer.json', '../routing/catalogue.py',
             '../routing/five.json', '../library/tools.py', '../scaling/policy.py',
             '../scaling/bank.py', '../scaling/bank.json', '../scaling/native.py',
             '../scaling/wide.cpp', '../codes/scan.c', '../codes/truth.py',
             '../codes/results/fit.json.gz', '../discovery/machine.cpp']
    return {p: sha256((HERE/p).read_bytes()).hexdigest() for p in paths}


def save(path, value):
    with path.open('xb') as f:
        f.write((json.dumps(value, sort_keys=True, indent=2)+'\n').encode())


def load(path):
    return json.loads(path.read_bytes())


def stream(out, stage):
    with gzip.open(out/f'{stage}.jsonl.gz') as f:
        for i, line in enumerate(f):
            row = json.loads(line)
            require(i == row['i'], 'archive order')
            yield row


def validate(out, stage):
    meta = load(out/f'{stage}.json')
    require(load(out/'lock.json') == sources() and meta['design'] == digest(sources()), 'source drift')
    ticket = load(out/f'{stage}-seed.json')
    require(ticket['seed'] == meta['seed'], 'seed drift')
    for suffix, field in [('', 'hash'), ('-times', 'time_hash')]:
        with gzip.open(out/(stage+suffix+'.jsonl.gz')) as f:
            h = sha256()
            for block in iter(lambda: f.read(1 << 20), b''):
                h.update(block)
            require(h.hexdigest() == meta[field], 'archive drift')
    if stage == 'fit':
        require(ticket['fit'] is None and meta['fit'] is None, 'unexpected parent')
    if stage == 'test':
        require(ticket['fit'] == meta['fit'] == digest(load(out/'fit.json')), 'unsealed fit')
        require(meta['generator'] == digest(load(out/'transfer.json')), 'population drift')
    return meta


def stage_run(out, stage, replay=False):
    require(load(out/'lock.json') == sources(), 'source drift')
    assess = stage == 'test'
    fit = validate(out, 'fit') if assess else None
    seal = digest(fit) if fit else None
    recorded = validate(out, stage) if replay else None
    if replay:
        seed = recorded['seed']
    else:
        seed = secrets.token_hex(16)
        save(out/(stage+'-seed.json'), dict(seed=seed, fit=seal))
    require(not fit or seed != fit['seed'], 'seed collision')
    library()
    lemmas()
    bank = None
    generator = None
    if assess:
        # Never invoked by the pilot or fitting. No solver outcome enters this generator.
        dataset = generate()
        generator = digest(dataset)
        if replay:
            require(generator == recorded['generator'], 'generator replay')
        else:
            save(out/'transfer.json', dataset)
        bank = (out/'transfer.json', generator)
        print('Transfer', len(dataset['laws']), 'premises', len(dataset['statements']),
              'pairs', sum(z[-1] for z in dataset['statements']), 'joins', flush=True)
    start, cpu = time.perf_counter(), time.process_time()
    h, clock = sha256(), sha256()
    results = []
    entries = (zip(stream(out, 'fit'), stream(out, 'fit-times'), strict=True)
               if assess else ((None, None) for _ in range(N)))
    if replay:
        times = iter(stream(out, stage+'-times'))
    else:
        target = gzip.open(out/(stage+'.jsonl.gz'), 'xb', compresslevel=3)
        stamps = gzip.open(out/(stage+'-times.jsonl.gz'), 'xb', compresslevel=3)
    try:
        for i, (row, train_times) in enumerate(entries):
            record, measurements = (test(export(row), seed, bank) if assess else train(i, seed))
            require(record['i'] == i, 'run index')
            line = canonical(record)
            h.update(line)
            if replay:
                # Recompute decisions and work exactly. Rescore real elapsed
                # budgets from the original sealed per-task timestamps.
                measurements = next(times)['times']
            else:
                stamp = canonical(dict(i=i, times=measurements))
                clock.update(stamp)
                target.write(line)
                stamps.write(stamp)
            if assess:
                results.append(scores(record, train_times['times'], measurements))
            if (i+1) % 32 == 0:
                print(stage, i+1, 'of', N, round(time.perf_counter()-start, 1), 's', flush=True)
        require(i+1 == N, 'length')
        if replay:
            require(next(times, None) is None, 'timing length')
    finally:
        if not replay:
            target.close()
            stamps.close()
    if assess:
        result = summary(results)
        if replay:
            require(result == load(out/'summary.json'), 'summary drift')
        else:
            save(out/'summary.json', result)
    meta = dict(design=digest(sources()), seed=seed, fit=seal, generator=generator,
                hash=h.hexdigest(), time_hash=recorded['time_hash'] if replay else clock.hexdigest(),
                wall_seconds=time.perf_counter()-start, cpu_seconds=time.process_time()-cpu,
                system=platform.platform(), python=platform.python_version(), numpy=np.__version__)
    require(sources() == load(out/'lock.json'), 'changed during execution')
    if replay:
        require(meta['hash'] == recorded['hash'], 'decision or cost drift')
    else:
        save(out/(stage+'.json'), meta)
    print('PASS', stage, meta, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['lock', 'fit', 'test', 'replay'])
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    if args.stage == 'lock':
        args.out.mkdir(parents=True, exist_ok=True)
        require(not any(args.out.iterdir()), 'nonempty destination')
        save(args.out/'lock.json', sources())
        print('Design SHA-256', digest(sources()))
    elif args.stage == 'replay':
        for phase in ('fit', 'test'):
            stage_run(args.out, phase, True)
    else:
        stage_run(args.out, args.stage)
