"""Seal the development evidence, freeze the programs, then draw the panel seed."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import platform
import secrets
import time

import numpy as np

from ..codes.truth import REPS
from ..scaling.policy import canonical, digest, require
from .domain import (HERE, OUT, SHAPES, anchors, assessment, development, inventory,
                     leaves, read)
from .evidence import measure, unpack
from .induce import induce
from .policy import Panel, evaluate, tune
from .proof import certify


def sources():
    files = ('__init__.py', 'domain.py', 'evidence.py', 'induce.py', 'policy.py', 'proof.py',
             'run.py', 'PROTOCOL.md', '../depth/audit.py', '../depth/enumerate.cpp',
             '../depth/results/counterexample.json', '../depth/results/graph.json.gz',
             '../codes/results/fit.json.gz', '../selection/results/transfer.json',
             '../certificates/results/counterexamples.json', '../codes/truth.py',
             '../scaling/policy.py')
    return {f: sha256((HERE/f).read_bytes()).hexdigest() for f in files}


def write(path, value):
    with path.open('x', encoding='utf8', newline='\n') as f:
        json.dump(value, f, indent=2, sort_keys=True)
        f.write('\n')


def record(path, value, replay):
    if replay:
        require(read(path) == value, 'changed '+path.name)
    else:
        write(path, value)


def evidence(path):
    with gzip.open(path, 'rb') as f:
        return json.load(f)


def keep(path, data, replay):
    if replay:
        require(evidence(path) == data, 'evidence drift')
    else:
        with gzip.open(path, 'xb') as f:
            f.write(canonical(data))
    return digest(data)


def lock(out):
    out.mkdir(exist_ok=True, parents=True)
    require(not any(out.iterdir()), 'target not empty')
    design = dict(sources=sources(), inventory=inventory())
    write(out/'lock.json', design)
    print('Design', digest(design), flush=True)


def validate(out):
    design = read(out/'lock.json')
    require(design == dict(sources=sources(), inventory=inventory()), 'source or input drift')
    return digest(design)


def sensitivity(data):
    bridge, old = anchors()
    past = {(i, j) for i, j, _ in old}
    sub = [p for p in data['paths'] if tuple(p[:3]) != bridge
           and not {tuple(p[:2]), tuple(p[1:3])} & past]
    reduced = dict(paths=sub, partials=data['partials'])
    laws = induce(reduced)
    claims = certify(laws)
    policy = tune(Panel(reduced, laws), laws, claims, 'proven')['best']
    return dict(paths=len(sub), policy=policy, atoms={r: a['atoms'] for r, a in laws.items()},
                proven={r: a['proven'] for r, a in laws.items()})


def fit(out, replay=False):
    design = validate(out)
    start = time.perf_counter_ns()
    data = measure(development(), True)
    measured = time.perf_counter_ns()
    initial = induce(data, False)
    empirical = tune(Panel(data, initial), initial, {}, 'empirical')
    learned = time.perf_counter_ns()
    laws = induce(data)
    require(all(initial[r]['empirical'] == laws[r]['empirical'] for r in initial), 'empirical drift')
    claims = certify(laws)
    confirmed = tune(Panel(data, laws), laws, claims, 'proven')
    done = time.perf_counter_ns()
    model = dict(design=design, laws=laws, proofs=claims, with_proofs=confirmed,
                 without_proofs=empirical, removal=sensitivity(data), positives=sum(
                     x[4] == 0 for x in data['paths']),
                 development=keep(out/'development.json.gz', data, replay))
    record(out/'fit.json', model, replay)
    if not replay:
        write(out/'training_clock.json', dict(evidence_ns=measured-start, empirical_ns=learned-measured,
                                              certified_ns=done-learned))
    require(validate(out) == design, 'source changed')
    print('Fit', digest(model), confirmed['best'], empirical['best'], flush=True)
    return model


def verdict(reports):
    prior = set()
    with gzip.open(HERE/'../depth/results/graph.json.gz') as f:
        for _, r, t, _ in json.load(f)['maps']:
            prior.add((REPS[r], REPS[t]))
    earned, strict = set(), set()
    for panel in reports.values():
        for name, dest in [('learned', earned), ('strict', strict)]:
            dest.update(map(tuple, panel['arms'][name]['families']))
    arms = [x['arms'] for x in reports.values()]
    delta = earned-strict
    clean = all(a['learned']['missed'] == 0 for a in arms)
    return dict(retained=clean, enabled=clean and any(a['strict']['missed'] > 0 for a in arms),
                panel_gain=any(p['added_families'] for p in reports.values()),
                union_gain=sorted(map(list, delta)), extra_over_old=sorted(map(list, delta-prior)),
                prior_families=len(prior), learned_families=len(earned), strict_families=len(strict),
                work_margin=all(100*a['learned']['work'] <= 95*a['direct']['work'] for a in arms),
                superior_to={name: all(a['learned']['total'] > a[name]['total'] for a in arms)
                             for name in ('direct', 'strict', 'fixed', 'empirical')})


def test(out, replay=False):
    design = validate(out)
    model = read(out/'fit.json')
    require(model['design'] == design and model['proofs'] == certify(model['laws']), 'fit drift')
    require(digest(evidence(out/'development.json.gz')) == model['development'], 'training drift')
    if not replay:
        write(out/'seed.json', dict(fit=digest(model), seed=secrets.token_hex(16)))
    ticket = read(out/'seed.json')
    require(digest(model) == ticket['fit'], 'changed policy')
    panels, clocks = {}, {}
    for k in SHAPES:
        started = time.perf_counter_ns()
        paths = assessment(k, ticket['seed'])
        data = measure(paths)
        stamp = time.perf_counter_ns()
        result = evaluate(data, model, ticket['seed'])
        clock = time.perf_counter_ns()
        result['graph'] = keep(out/(str(k)+'.json.gz'), data, replay)
        panels[str(k)] = result
        clocks[str(k)] = dict(evidence_ns=stamp-started, score_ns=clock-stamp)
        print(k, len(paths), [(name, len(a['pairs']), a['total'], a['missed'])
                             for name, a in result['arms'].items()], flush=True)
    require(validate(out) == design and read(out/'fit.json') == model, 'source change')
    summary = dict(ticket=ticket, panels=panels, decision=verdict(panels))
    record(out/'summary.json', summary, replay)
    if not replay:
        write(out/'timing.json', dict(panels=clocks, python=platform.python_version(),
                                      system=platform.platform(), numpy=np.__version__,
                                      summary=digest(summary)))
    require(read(out/'timing.json')['summary'] == digest(summary), 'summary drift')
    print('Verified' if replay else 'Recorded', digest(summary), summary['decision'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('lock', 'fit', 'test', 'replay'))
    parser.add_argument('out', type=Path, nargs='?', default=OUT)
    args = parser.parse_args()
    if args.stage == 'lock':
        lock(args.out)
    if args.stage in ('fit', 'replay'):
        fit(args.out, args.stage == 'replay')
    if args.stage in ('test', 'replay'):
        test(args.out, args.stage == 'replay')
