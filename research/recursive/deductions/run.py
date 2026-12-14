"""Precommit the public feasibility test. Never generate reserved cases."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import platform
import secrets
import time

from ..integrals.fields import GROUPS, canonical, digest, read, require
from ..integrals.run import write
from .bank import HERE, OUT, generate, layout
from .gate import LIMITS, diagnose
from .language import build
from .ledger import measure


def design():
    local = ('__init__.py', 'bank.py', 'algebra.py', 'language.py', 'ledger.py',
             'gate.py', 'run.py', 'PROTOCOL.md')
    deps = ('__init__.py', 'fields.py', 'solver.py', 'language.py', 'panel.py',
            'audit.py', 'run.py', 'gate.py')
    files = [*local, *('../integrals/'+s for s in deps)]
    reg, levels = build()
    return dict(sources={f: sha256((HERE/f).read_bytes()).hexdigest() for f in files},
                bank=layout(), limits=LIMITS, sizes=list(map(len, levels)),
                registry=digest(reg.records))


def validate(out):
    d = read(out/'lock.json')
    require(design() == d, 'source drift')
    return digest(d)


def lock(out):
    out.mkdir(parents=True, exist_ok=True)
    require(not any(out.iterdir()), 'use a new folder')
    spec = design()
    write(out/'lock.json', spec)
    print('Design', digest(spec), flush=True)


def evidence(out):
    with gzip.open(out/'pilot.json.gz') as stream:
        return json.load(stream)


def execute(out, replay):
    lock_id = validate(out)
    if not replay:
        write(out/'seed.json', dict(lock=lock_id, public=secrets.token_hex(16)))
    seed = read(out/'seed.json')
    require(seed['lock'] == lock_id, 'seed binding')
    reg, levels = build()
    start, cpu = time.perf_counter(), time.process_time()
    data = generate(seed['public'])
    screened = time.perf_counter()
    print('Screened', data['excluded'], flush=True)
    for g in GROUPS:
        for entry in data['groups'][g]:
            entry['ledger'] = measure(entry['case'])
            require(entry['ledger']['positive'] == bool(entry['planted']), 'screen disagreement')
        print(g, round(time.perf_counter()-start, 2), flush=True)
    measured = time.perf_counter()
    summary = diagnose(data, reg, levels)
    summary.update(evidence=digest(data), seed=seed, excluded=data['excluded'])
    done = time.perf_counter()
    require(lock_id == validate(out), 'lock changed')
    if replay:
        require(data == evidence(out) and summary == read(out/'summary.json'), 'replay drift')
    else:
        with gzip.open(out/'pilot.json.gz', 'xb') as stream:
            stream.write(canonical(data))
        write(out/'summary.json', summary)
        write(out/'clock.json', dict(python=platform.python_version(), platform=platform.platform(),
                                     screen_s=screened-start, measure_s=measured-screened,
                                     gate_s=done-measured, cpu_s=time.process_time()-cpu))
    print('Summary', digest(summary), summary['gates'], summary['chains'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('lock', 'pilot', 'replay'))
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    if args.action == 'lock':
        lock(args.out)
    else:
        execute(args.out, args.action == 'replay')
