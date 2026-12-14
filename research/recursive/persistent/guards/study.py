"""Public trial of verified dependence checks and repairs learned from failures."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
from pathlib import Path
import secrets
import tempfile
import time

from ..library import digest, encode, require
from ..reductions.study import read, write
from ..scheduling.environment import check
from ..scheduling.study import flatten
from ...integrals.audit import canonical_field, symbols
from ...integrals.fields import monomials
from ...loop3.domain import LIMIT
from .engine import GuardEngine, admissions, build, settings
from .environment import HERE, ROUNDS, SIZE, sources, window
from .opportunity import screen
from .run import deploy
from .scheduler import MODES

OUT = HERE/'results'
MAIN = 'patched_fixed'
TIMED = ('fixed_base', 'fixed_once', MAIN, 'patched_fixed_early', 'once')
CUTS = {'remedy': MAIN, 'watch': 'patched_fixed_early', 'plan': 'combined'}


def design():
    files = sources()
    for name in ('study.py', 'PROTOCOL.md', 'run.py'):
        files[name] = sha256((HERE/name).read_bytes()).hexdigest()
    return dict(sources=files, main=MAIN, arms=list(MODES), rounds=ROUNDS, cuts=CUTS)


def stream(seed, order):
    return [e for i in range(1, ROUNDS+1) for e in window(seed, i, order)]


def compare(method, cases, cut=None):
    scheduler = build(method, cut)
    return [scheduler.process(e['case']) for e in cases]


def tally(entries, receipts):
    totals, effort = Counter(), Counter()
    for e, r in zip(entries, receipts, strict=True):
        case = e['case']
        require(check(case, r) == int(bool(e['witness'])) == int(bool(r['answer'])),
                'classification drift')
        n = len(monomials(case['degree']))
        totals['work'] += r['work']
        totals['in_budget'] += int(r['work'] <= LIMIT*n*n)
        totals['solves'] += int(bool(r['answer']) and r['work'] <= LIMIT*n*n)
        totals[r['event']] += 1
        totals['saved'] += int(r['saved'] == 'saved')
        t = r['attempt']
        if t:
            effort.update(t['charges'])
            totals['trials'] += 1
            zeros = t.get('zeros', [])
            if zeros:
                totals['breakdowns'] += 1
                totals['zero_rows'] += len(zeros)
                totals['early'] += int(any(z['early'] for z in zeros))
                if t['answer'] is not None:
                    totals['rescues'] += 1
                    totals['extra_rows'] += len(t['steps'])+len(zeros)-(n-1)
                    totals['saved_rescue'] += int(r['saved'] == 'saved')
            for p in t.get('probes', []):
                totals['hits' if p['used'] else 'misses'] += 1
            totals['rules'] += sum(not a['withdrawn'] for a in t.get('admissions', []))
            totals['remedies'] += sum(not a['withdrawn'] for a in t.get('remedies', []))
            totals['cuts'] += int(t['outcome'] == 'cut')
    return dict(totals, charges=dict(effort),
                windows=[sum(r['work'] for r in receipts[i:i+SIZE])
                         for i in range(0, len(entries), SIZE)])


def target(kind, data, entries):
    """First admission with a later concrete use, preferring a recovered plan."""
    options = []
    for cut, key in admissions(data):
        if cut[0] != kind:
            continue
        event = cut[1]
        previous = data[event-1]['attempt'] or {}
        if kind == 'plan' and not (previous.get('zeros') and previous['successor']):
            continue
        for j in range(event, len(data)):
            t = data[j]['attempt'] or {}
            if kind == 'remedy':
                used = any(p['key'] == key and p['used'] for p in t.get('probes', []))
            elif kind == 'watch':
                used = (entries[event-1]['case']['degree'] == entries[j]['case']['degree']
                        and any(z['row'] == int(cut[2]) and z['early'] for z in t.get('zeros', [])))
            else:
                used = t.get('key') == key and t['answer'] is not None
            if used:
                return cut, key, j+1
        options.append((cut, key, None))
    return options[0] if options else None


def intervene(engine, records, cases, tmp):
    interventions = {}
    for kind, method in CUTS.items():
        original = records[method]
        choice = target(kind, original, cases)
        if choice is None:
            continue
        cut, key, use = choice
        if method == MAIN:
            removed = flatten(engine.fork(tmp/kind, cut=cut))
        else:
            removed = compare(method, cases, cut)
        pos = cut[1]-1
        require(removed[:pos] == original[:pos], 'prefix drift')
        r = removed[pos]
        if kind == 'plan':
            require(r['saved'] == 'withdrawn', 'plan retained')
        else:
            field = 'admissions' if kind == 'watch' else 'remedies'
            require(any(a['key'] == key and a['withdrawn'] for a in r['attempt'][field]),
                    'rule retained')
        require(compare(method, cases) == original, 'restore drift')
        records['without_'+kind] = removed
        interventions[kind] = dict(cut=cut, key=key, use=use, method=method,
                                   changed=sum(a != b for a, b in zip(original[pos+1:], removed[pos+1:])),
                                   recovered=any(k == key for _, k in admissions(removed[pos+1:])),
                                   delta=sum(r['work'] for r in removed)-sum(r['work'] for r in original))
    restored = engine.fork(tmp/'restore')
    require(restored.head == engine.head and restored.history == engine.history, 'restoration failed')
    return dict(cuts=interventions, restored=restored.head)


def clocks(batch):
    measurements = {name: [] for name in TIMED}
    for i in range(len(TIMED)):
        for name in TIMED[i:]+TIMED[:i]:
            start = time.perf_counter()
            got = compare(name, batch['entries'])
            elapsed = time.perf_counter()-start
            require(got == batch['runs'][name], 'timing discrepancy')
            measurements[name].append(elapsed)
            del got
    return measurements


def experiment(seed, folder, tmp):
    engine = GuardEngine.start(folder/'journal', settings(seed, method=MAIN))
    for i in range(ROUNDS):
        if i == ROUNDS//2:
            sample = engine.export()
            engine = GuardEngine(folder/'journal')
        engine.step()
        print(i+1, engine.status(), flush=True)
    evidence, metrics = {}, {}
    mixed = stream(seed, 'mixed')
    require(len({canonical_field([symbols(p) for p in e['case']['field']])
                 for e in mixed}) == SIZE*ROUNDS, 'duplicate field')
    for order in ('mixed', 'clustered'):
        entries = stream(seed, order)
        require(sorted(map(digest, entries)) == sorted(map(digest, mixed)), 'stream mismatch')
        records = {name: compare(name, entries) for name in MODES}
        require([r['work'] for r in records['direct']] ==
                [r['work'] for r in records['prior']], 'wrong direct control')
        if order == 'mixed':
            require(records[MAIN] == flatten(engine), 'restart drift')
            intervention = intervene(engine, records, entries, tmp)
        evidence[order] = dict(entries=entries, runs=records)
        metrics[order] = {k: tally(entries, rows) for k, rows in records.items()}
        print(order, {k: r['work'] for k, r in metrics[order].items()}, flush=True)
    for e in mixed[len(mixed)//2:]:
        case = e['case']
        solution = deploy(sample, case)
        if any(p['used'] for p in (solution['result']['attempt'] or {}).get('probes', [])):
            break
    return (dict(catalog=engine.export(), example_catalog=sample, case=case, solution=solution),
            engine.status(), evidence, metrics, intervention)


def evaluate(metrics):
    def passes(a, b):
        return all(20*m[a]['work'] <= 19*m[b]['work'] and m[a]['solves'] >= m[b]['solves']
                   for m in metrics.values())

    def beats(a, controls):
        return all(passes(a, b) for b in controls)
    return dict(early=beats('learned', ['early', 'direct', 'fixed', 'once']),
                recovery=beats('fixed_once', ['fixed_base', 'fixed', 'once', 'prior']),
                memory=beats(MAIN, ['fixed_once', 'recover_once', 'early_once', 'recover_early']),
                full=beats('combined', ['recover', 'recover_early', 'fixed_once', MAIN]))


def run(out, replay):
    lock = design()
    require(read(out/'lock.json') == lock, 'changed design')
    start = time.perf_counter()
    preflight = screen()
    if replay:
        require(read(out/'preflight.json') == preflight, 'old opportunity drift')
    else:
        write(out/'preflight.json', preflight)
        write(out/'seed.json', dict(lock=digest(lock), screen=digest(preflight),
                                    public=secrets.token_hex(16)))
    draw = read(out/'seed.json')
    require(draw['lock'] == digest(lock) and draw['screen'] == digest(preflight), 'unbound draw')
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        files, status, data, scores, intervention = experiment(draw['public'], tmp if replay else out, tmp)
        files['summary'] = dict(draw=draw, status=status, metrics=scores, intervention=intervention,
                                decisions=evaluate(scores), evidence=digest(data),
                                catalog=digest(files['catalog']))
        for name, obj in files.items():
            path = out/(name+'.json')
            if replay:
                require(encode(obj) == path.read_bytes(), name+' drift')
            else:
                write(path, obj)
        path = out/'proofs.json.gz'
        if replay:
            require(gzip.decompress(path.read_bytes()) == encode(data), 'receipts drift')
            require(GuardEngine(out/'journal').head == status['head'], 'journal drift')
        else:
            with path.open('xb') as f:
                f.write(gzip.compress(encode(data), mtime=0))
            write(out/'clock.json', dict(study_s=time.perf_counter()-start,
                                         stream_s=clocks(data['mixed'])))
        require(design() == lock, 'changed sources')
        print(files['summary']['decisions'], intervention)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['lock', 'pilot', 'replay'])
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    if args.action == 'lock':
        args.out.mkdir(parents=True, exist_ok=False)
        lock = design()
        write(args.out/'lock.json', lock)
        print(digest(lock))
    else:
        run(args.out, args.action == 'replay')
