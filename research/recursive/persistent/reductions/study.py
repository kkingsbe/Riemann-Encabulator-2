"""Public replication for the symbolic operations extension."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import gzip
from pathlib import Path
import secrets
import tempfile
import time

from ..engine import sources as engine_sources
from ..library import digest, encode, require
from ...integrals.audit import canonical_field, symbols
from ...loop3.domain import LIMIT, SPEC, certificate, execute, features, verify_answer
from .engine import ReductionEngine, load, settings
from .environment import HERE, fresh, sources
from .solver import LEGACY, POLICY, prepare, solve

OUT = HERE/'results'
ROUNDS = 6


def design():
    files = sources()
    files.update({'../'+k: v for k, v in engine_sources().items()})
    for name in ('study.py', 'PROTOCOL.md', 'run.py'):
        files[name] = sha256((HERE/name).read_bytes()).hexdigest()
    return dict(sources=files, rounds=ROUNDS, config=settings('PUBLIC'))


def write(path, obj):
    with path.open('xb') as f:
        f.write(encode(obj))


def read(path):
    return json.loads(path.read_bytes())


def public_bank(seed):
    """Return public inputs and fixed measurements, kept out of the miner."""
    seen, stats, cases = set(), Counter(), []
    for g in range(1, ROUNDS+1):
        for e in fresh(seed, 2*g):
            case = e['case']
            sig = canonical_field([symbols(p) for p in case['field']])
            require(sig not in seen, 'duplicate field')
            seen.add(sig)
            prepared = prepare(case)
            s = prepared[0]
            cert = certificate(case)
            flags, inspect = features(s.field, case['degree'])
            name, depth = LEGACY.route(POLICY['root'], flags)
            baseline = {}
            for k in SPEC['atoms']:
                result = execute(k, s.field, s.terms)
                verify_answer(cert, result)
                baseline[k] = result['work']
                stats[k] += result['work']
            baseline['legacy'] = baseline[name]+inspect+depth
            stats['legacy'] += baseline['legacy']
            stats['floor'] += s.cost+inspect+depth
            stats['headroom'] += len(s.cols)-int(bool(e['witness']))
            stats['positive'] += int(bool(e['witness']))
            stats['residual'] += int(bool(s.rows))
            stats['replaced'] += e['attempt']
            cases.append((e, prepared, cert, baseline))
    best = min([*SPEC['atoms'], 'legacy'], key=lambda k: stats[k])
    return cases, dict(cases=len(cases), best=best, totals=dict(stats),
                       maximum_saving=stats[best]-stats['floor'])


def discover_runs(path, tmp, seed):
    journal = path/'journal'
    run = ReductionEngine.start(journal, settings(seed))
    first = None
    for i in range(ROUNDS):
        run = ReductionEngine(journal)
        e = run.step()
        if not i:
            first = run.export()
        print(i+1, 'proposals', e['proposals'], 'admissions', len(e['admitted']), flush=True)
    full = run.export()
    libraries = dict(first=load(first), learned=load(full))
    histories = dict(learned=run.history)
    cuts = []
    for i in (0, 1):
        group = run.history[i]['admitted']
        if not group:
            continue
        key = group[0]['key']
        arm = 'remove'+str(i+1)
        alt = run.fork(tmp/arm, cut=[i+1, key])
        libraries[arm] = load(alt.export())
        histories[arm] = alt.history
        cuts.append(dict(arm=arm, key=key, recovered=key in alt.lib.records,
                         next_proposals=alt.history[i+1]['proposals'], status=alt.status()))
    # Rebuild the original searches in a separate journal without either intervention.
    restored = run.fork(tmp/'restored')
    require(restored.head == run.head and restored.history == run.history, 'restore failed')
    return run, full, libraries, histories, cuts


def experiment(cases, libraries):
    arms = ['none', 'direct', *libraries]
    stats = {arm: Counter() for arm in arms}
    evidence = []
    signatures = Counter()
    for entry, prepared, cert, baseline in cases:
        rec = {}
        for arm in arms:
            library = libraries.get(arm, libraries['learned'])
            mode = arm if arm in ('none', 'direct') else 'learned'
            result = solve(entry['case'], library, mode=mode, prepared=prepared, cert=cert)
            rec[arm] = result
            require(bool(result['answer']) == bool(entry['witness']), 'classification drift')
            s = stats[arm]
            s['work'] += result['work']
            s['solves'] += int(bool(result['answer']) and
                               result['work'] <= LIMIT*len(prepared[0].terms)**2)
            s['extra'] += len(result['extra'])
            s['reduced'] += int(bool(result['extra']))
            s['resolved'] += int(bool(result['extra']) and result['after'] == int(bool(entry['witness'])))
            s['facts'] += len(result['trace'])
            s['short'] += sum(len(t['result']) <= 2 for t in result['trace'])
            s['overhead'] += sum(result['charges'].values())
            if arm == 'learned':
                signatures.update(t['key'] for t in result['trace'])
        evidence.append(dict(entry=entry, baseline=baseline, runs=rec))
    for arm in ('first', 'direct', 'none', *[k for k in arms if k.startswith('remove')]):
        cmp = Counter()
        for record in evidence:
            a, b = record['runs']['learned'], record['runs'][arm]
            cmp['more'] += int(a['after'] < b['after'])
            cmp['fewer'] += int(a['after'] > b['after'])
            cmp['less_work'] += int(a['work'] < b['work'])
        stats[arm]['learned_comparison'] = dict(cmp)
    return evidence, dict(arms={k: dict(v) for k, v in stats.items()}, uses=dict(signatures))


def run(out, replay):
    lock = design()
    require(read(out/'lock.json') == lock, 'design changed')
    if not replay:
        write(out/'seed.json', dict(lock=digest(lock), public=secrets.token_hex(16)))
    draw = read(out/'seed.json')
    require(draw['lock'] == digest(lock), 'unbound draw')
    seed = draw['public']
    start, cpu = time.perf_counter(), time.process_time()
    cases, preflight = public_bank(seed)
    print('Opportunity', preflight, flush=True)
    screen = time.perf_counter()
    if not replay:
        write(out/'preflight.json', preflight)
    else:
        require(read(out/'preflight.json') == preflight, 'baseline drift')
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        run, full, libraries, histories, cuts = discover_runs(tmp if replay else out, tmp, seed)
        learned = time.perf_counter()
        data, results = experiment(cases, libraries)
        report = dict(draw=draw, preflight=digest(preflight), results=results, cuts=cuts,
                      status=run.status(), operations=digest(full), histories=digest(histories),
                      evidence=digest(data))
        examples = [e for e in data if e['runs']['learned']['extra']]
        example = max(examples or data, key=lambda e: len(e['runs']['learned']['extra']))
        outputs = dict(summary=report, operations=full, case=example['entry']['case'],
                       solution=example['runs']['learned'])
        for k, value in outputs.items():
            file = out/(k+'.json')
            if replay:
                require(read(file) == value, k+' drift')
            else:
                write(file, value)
        for k, obj in [('proofs', data), ('histories', histories)]:
            file = out/(k+'.json.gz')
            if replay:
                require(json.loads(gzip.decompress(file.read_bytes())) == obj, k+' drift')
            else:
                with file.open('xb') as f:
                    f.write(gzip.compress(encode(obj), mtime=0))
    require(lock == design(), 'source changed')
    if replay:
        require(ReductionEngine(out/'journal').head == report['status']['head'], 'checkpoint drift')
    else:
        write(out/'clock.json', dict(preflight_s=screen-start, discovery_and_forks_s=learned-screen,
                                     validation_and_archive_s=time.perf_counter()-learned,
                                     cpu_s=time.process_time()-cpu))
    print('Summary', digest(report), report['status'], results['arms']['learned'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['lock', 'pilot', 'replay'])
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    if args.action == 'lock':
        args.out.mkdir(parents=True, exist_ok=False)
        spec = design()
        write(args.out/'lock.json', spec)
        print('Design', digest(spec))
    else:
        run(args.out, args.action == 'replay')
