"""Freeze the public pilot first. No assessment generation or fitting here."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import platform
import secrets
import time

from .fields import HERE, OUT, canonical, digest, layout, read, require
from .gate import LIMITS, diagnose
from .language import signatures, universe
from .panel import measure


def write(file, obj):
    with file.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(obj, stream, indent=2, sort_keys=True)
        stream.write('\n')


def read_data(out):
    with gzip.open(out/'pilot.json.gz') as f:
        return json.load(f)


def design():
    files = ('__init__.py', 'fields.py', 'language.py', 'solver.py', 'panel.py',
             'gate.py', 'run.py', 'PROTOCOL.md')
    reg = universe()
    specs = signatures(reg)
    return dict(sources={f: sha256((HERE/f).read_bytes()).hexdigest() for f in files},
                layout=digest(layout()), limits=LIMITS, registry=digest(reg.entries),
                expressions=len(specs), distinct=len({s for s, _ in specs.values()}))


def lock(out):
    out.mkdir(exist_ok=True, parents=True)
    require(not any(out.iterdir()), 'use a new directory')
    spec = design()
    write(out/'lock.json', spec)
    print('Design', digest(spec), flush=True)


def validate(out):
    spec = read(out/'lock.json')
    require(spec == design(), 'design drift')
    return digest(spec)


def execute(out, replay):
    identity = validate(out)
    if not replay:
        write(out/'seed.json', dict(lock=identity, public_seed=secrets.token_hex(16)))
    draw = read(out/'seed.json')
    require(draw['lock'] == identity, 'seed binding')
    reg = universe()
    specs = signatures(reg)
    start = time.perf_counter()
    cpu = time.process_time()
    panels = measure(draw['public_seed'], specs)
    measured = time.perf_counter()
    print('Evidence', digest(panels), round(measured-start, 2), 'seconds', flush=True)
    summary = diagnose(panels, reg, specs)
    summary.update(draw=draw, evidence=digest(panels))
    done = time.perf_counter()
    require(validate(out) == identity, 'design changed')
    if replay:
        require(panels == read_data(out) and summary == read(out/'summary.json'), 'replay drift')
    else:
        with gzip.open(out/'pilot.json.gz', 'xb') as stream:
            stream.write(canonical(panels))
        write(out/'summary.json', summary)
        write(out/'clock.json', dict(python=platform.python_version(), os=platform.platform(),
                                     measure_s=measured-start, analyze_s=done-measured,
                                     cpu_s=time.process_time()-cpu))
    print('Decision', summary['gates'], 'proceed', summary['proceed'], digest(summary))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('lock', 'pilot', 'replay'))
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    if args.action == 'lock':
        lock(args.out)
    else:
        execute(args.out, args.action == 'replay')
