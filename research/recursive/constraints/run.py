"""Seal the design, train, then draw a separate test seed. Never overwrite evidence."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import gzip
import json
from pathlib import Path
import platform
import secrets
import time

import numpy as np

from .experiment import N, export, scores, summary, test
from .domain import HERE
from .policy import train
from ..scaling.policy import canonical, digest, require


def sources():
    paths = ['__init__.py', 'PROTOCOL.md', 'domain.py', 'build.py', 'bank.json', 'certificates.json',
             'reference.py', 'synthesis.py', 'policy.py', 'experiment.py', 'run.py', 'pilot.py',
             'pilot.json', '../structural/model.py', '../structural/checker.py',
             '../structural/domain.py', '../structural/features.py', '../structural/double.json',
             '../ranking/proposals.py', '../ranking/ranker.py',
             '../routing/catalogue.py', '../routing/policy.py', '../routing/native.py',
             '../routing/seven.cpp', '../routing/bank.json', '../routing/five.json',
             '../routing/reference.py', '../library/tools.py',
             '../scaling/bank.py', '../scaling/bank.json', '../scaling/policy.py',
             '../scaling/native.py', '../scaling/wide.cpp',
             '../codes/scan.c', '../codes/truth.py', '../codes/results/fit.json.gz',
             '../discovery/machine.cpp', '../discovery/independent.py']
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
            require(i == row['i'], 'run order')
            yield row


def validate(out, stage):
    meta = load(out/f'{stage}.json')
    require(meta['design'] == digest(sources()) and load(out/'lock.json') == sources(), 'design drift')
    require(meta['seed'] == load(out/f'{stage}-seed.json')['seed'], 'seed mismatch')
    with gzip.open(out/f'{stage}.jsonl.gz') as f:
        checksum = sha256()
        for chunk in iter(lambda: f.read(1024*1024), b''):
            checksum.update(chunk)
        require(checksum.hexdigest() == meta['hash'], 'archive drift')
    if stage == 'test':
        require(load(out/'test-seed.json')['fit'] == meta['fit'], 'unbound test seed')
        require(meta['fit'] == load(out/'fit.json')['hash'], 'fit mismatch')
    return meta


def work(job):
    stage, args = job
    start = time.process_time()
    result = (train if stage == 'fit' else test)(args)
    return result, time.process_time()-start


def stage_run(stage, out, jobs, replay=False):
    require(load(out/'lock.json') == sources(), 'design drift')
    seed_file = out/f'{stage}-seed.json'
    fit = validate(out, 'fit') if stage == 'test' else None
    if replay:
        seed = validate(out, stage)['seed']
    else:
        seed = secrets.token_hex(16)
        save(seed_file, dict(seed=seed, fit=fit['hash'] if fit else None))
    require(not fit or seed != fit['seed'], 'seed collision')
    inputs = range(N) if not fit else map(export, stream(out, 'fit'))
    start, cpu = time.perf_counter(), time.process_time()
    worker_cpu = 0.0
    h = sha256()
    rows = []
    target = None if replay else gzip.open(out/f'{stage}.jsonl.gz', 'xb', compresslevel=4)
    try:
        with ProcessPoolExecutor(jobs) as pool:
            for i, (record, seconds) in enumerate(pool.map(work, ((stage, (v, seed)) for v in inputs))):
                require(i == record['i'], 'order')
                worker_cpu += seconds
                line = canonical(record)
                if target is not None:
                    target.write(line)
                h.update(line)
                if fit:
                    rows.append(scores(record))
                if (i+1) % 64 == 0:
                    print(stage, i+1, 'of', N, round(time.perf_counter()-start, 1), 's', flush=True)
        require(i+1 == N, 'incomplete run')
    finally:
        if target is not None:
            target.close()
    if fit:
        result = summary(rows)
        if replay:
            require(result == load(out/'summary.json'), 'summary drift')
        else:
            save(out/'summary.json', result)
    meta = dict(design=digest(sources()), seed=seed, fit=fit['hash'] if fit else None,
                hash=h.hexdigest(), wall_seconds=time.perf_counter()-start, workers=jobs,
                cpu_seconds=worker_cpu+time.process_time()-cpu, system=platform.platform(),
                python=platform.python_version(), numpy=np.__version__)
    require(load(out/'lock.json') == sources(), 'source changed during execution')
    if replay:
        require(meta['hash'] == load(out/f'{stage}.json')['hash'], 'replay drift')
    else:
        save(out/f'{stage}.json', meta)
    print('PASS', stage, meta, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['lock', 'fit', 'test', 'replay'])
    parser.add_argument('out', type=Path)
    parser.add_argument('--jobs', type=int, default=6)
    opts = parser.parse_args()
    if opts.stage == 'lock':
        opts.out.mkdir(parents=True, exist_ok=True)
        require(not any(opts.out.iterdir()), 'expected empty output directory')
        save(opts.out/'lock.json', sources())
        print('Design SHA-256', digest(sources()))
    elif opts.stage == 'replay':
        for s in ('fit', 'test'):
            stage_run(s, opts.out, opts.jobs, True)
    else:
        stage_run(opts.stage, opts.out, opts.jobs)
