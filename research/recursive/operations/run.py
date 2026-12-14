"""Freeze the experiment, fit, draw a seed and run isolated deployments."""
import argparse
from hashlib import sha256
from pathlib import Path
import platform
import secrets
import subprocess
import sys
from time import perf_counter_ns as now

from ..conjectures.domain import OUT as OLD, read, validate_leaves
from ..conjectures.run import evidence, keep, record, validate as old_validate, write
from ..depth.audit import native
from ..scaling.policy import digest, require
from .compiler import (FIXED, derive, empirical, fixed_choice, load, plan, prior,
                       search, training)
from .domain import PANELS, inventory, sample
from .engine import Trial, helpers, premise
from .reach import HERE, OUT, preflight
from .score import ARMS, ROUNDS, compare, verdict

MODULE = 'research.recursive.operations.run'


def design(out):
    files = ('__init__.py', 'reach.py', 'domain.py', 'compiler.py', 'engine.py', 'partial.cpp',
             'score.py', 'run.py', 'PROTOCOL.md', '../conjectures/results/lock.json',
             '../conjectures/results/fit.json', '../conjectures/results/seed.json',
             '../conjectures/results/summary.json', '../depth/closure.py', '../depth/symbolic.py',
             '../certificates/results/library.jsonl.gz')
    sources = {p: sha256((HERE/p).read_bytes()).hexdigest() for p in files}
    return dict(sources=sources, inputs=inventory(), prior=old_validate(OLD),
                reach=digest(read(out/'reach.json')))


def validate(out):
    current = design(out)
    require(current == read(out/'lock.json'), 'design drift')
    return digest(current)


def warm(paths):
    keys = {i for path in paths for i in path}
    validate_leaves(keys)
    for i in keys:
        premise(i)
    native()
    helpers()


def fit(out, replay=False):
    lock = validate(out)
    paths = sample('development', 'study-8h-c')
    warm(paths)
    start = now()
    data = training(paths)
    measured = now()
    model = prior()
    proof = derive(model)
    certified = search(data, proof['tokens'])
    require(certified['missed'] == 0, 'development counterexample')
    certified['proof'] = proof
    proved = now()
    control = search(data, empirical(model))
    tuned = now()
    fallback = fixed_choice(data)
    done = now()
    obj = dict(lock=lock, development=keep(out/'development.json.gz', data, replay),
               compiled=certified, empirical=control, fallback=fallback)
    record(out/'fit.json', obj, replay)
    if not replay:
        write(out/'training_clock.json', dict(common_ns=measured-start, certified_ns=proved-measured,
                                             empirical_ns=tuned-proved, fallback_ns=done-tuned))
    require(lock == validate(out), 'fit source drift')
    print('Fitted', digest(obj), certified['plan'], control['plan'], fallback, flush=True)
    return obj


def deploy(arm, obj):
    if arm in FIXED:
        return arm, plan(FIXED[arm], {})
    if arm == 'empirical':
        return arm, obj['empirical']['plan']
    if arm == 'removed':
        return load(obj['compiled'], {}, None, obj['fallback'])
    require(arm in ('compiled', 'restored'), 'unknown intervention')
    model = prior()
    available = {'8H-B': digest([model['laws'], model['proofs']])}
    return load(obj['compiled'], available, model, obj['fallback'])


def worker(out, arm, replay):
    """No development traces, other arms' results or search state are loaded."""
    draw = read(out/'seed.json')
    start = now()
    obj = read(out/'fit.json')
    require(digest(obj) == draw['fit'], 'operation binding')
    method, program = deploy(arm, obj)
    times = dict(load_ns=now()-start)
    paths = {name: sample(name, draw['seed']) for name in PANELS if name != 'development'}
    warm(p for panel in paths.values() for p in panel)
    trace = {}
    for name, panel in paths.items():
        start = now()
        trace[name] = [Trial(p).apply(program) for p in panel]
        times[name+'_ns'] = now()-start
    key = keep(out/(arm+'.json.gz'), dict(method=method, plan=program, trace=trace), replay)
    if not replay:
        write(out/(arm+'_clock.json'), times)
    print(arm, method, key[:12], 'execution seconds', round((sum(times.values())-
          times['load_ns'])/1e9, 3), flush=True)


def test(out, replay=False):
    lock = validate(out)
    obj = read(out/'fit.json')
    require(lock == obj['lock'] and obj['development'] == digest(evidence(out/'development.json.gz')),
            'fit binding')
    if not replay:
        write(out/'seed.json', dict(fit=digest(obj), seed=secrets.token_hex(16)))
    draw = read(out/'seed.json')
    require(draw['fit'] == digest(obj), 'changed fit')
    for arm in ARMS:
        subprocess.run([sys.executable, '-B', '-m', MODULE, 'worker', '--arm', arm, '--out',
                        str(out), *(['--check'] if replay else [])], check=True)
    panels = {}
    traces = {arm: evidence(out/(arm+'.json.gz')) for arm in ARMS}
    for name in PANELS:
        if name == 'development':
            continue
        paths = sample(name, draw['seed'])
        runs = {arm: traces[arm]['trace'][name] for arm in ARMS}
        panels[name] = compare(name, paths, runs, obj, draw['seed'])
        panels[name]['proposals'] = keep(out/(name+'.json.gz'), list(map(list, paths)), replay)
    report = dict(draw=draw, panels=panels, arms=ARMS, rounds=ROUNDS, verdict=verdict(panels, obj))
    require(lock == validate(out), 'assessment source drift')
    record(out/'summary.json', report, replay)
    if not replay:
        write(out/'platform.json', dict(platform=platform.platform(), python=platform.python_version()))
    print('Assessment', digest(report), report['verdict']['superiority'], flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode', choices=['lock', 'fit', 'test', 'replay', 'worker'])
    ap.add_argument('--out', type=Path, default=OUT)
    ap.add_argument('--arm', choices=ARMS)
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    out = args.out.resolve()
    if args.mode == 'lock':
        require(not out.exists() or all(p.name in ('reach.json', 'closure.json.gz')
                                       for p in out.iterdir()), 'nonempty destination')
        preflight(out, (out/'reach.json').exists())
        write(out/'lock.json', design(out))
        print('Design', validate(out))
    elif args.mode == 'worker':
        worker(out, args.arm, args.check)
    elif args.mode == 'fit':
        fit(out)
    elif args.mode == 'test':
        test(out)
    else:
        validate(out)
        preflight(out, True)
        fit(out, True)
        test(out, True)


if __name__ == '__main__':
    main()
