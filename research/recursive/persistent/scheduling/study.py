"""Frozen public comparison on previously unseen template supports."""
import argparse
from collections import Counter
import gzip
from pathlib import Path
import secrets
import tempfile
import time

from ..library import digest, encode, require
from ..reductions.solver import LEGACY, POLICY, features
from ..reductions.study import read, write
from ...integrals.audit import canonical_field, symbols
from ...integrals.fields import monomials
from ...integrals.solver import inputs
from ...loop3.domain import LIMIT, execute
from .archive import PAYLOAD, load, opportunity, profile
from .engine import SchedulingEngine, settings
from .environment import HERE, ROUNDS, SIZE, check, sources, window
from .pivots import compile_pair
from .run import deploy
from .scheduler import ARMS, Scheduler

OUT = HERE/'results'
ORDERS = ('mixed', 'clustered')


def design():
    from hashlib import sha256
    files = sources()
    for name in ('study.py', 'PROTOCOL.md', 'run.py'):
        files[name] = sha256((HERE/name).read_bytes()).hexdigest()
    return dict(sources=files, rounds=ROUNDS, arms=list(ARMS), orders=list(ORDERS))


def screen():
    prior, new = profile(), opportunity()
    require(prior['at_50'] < prior['discovery'] and
            new['margin']*20 >= new['fixed'], 'revisit opportunity before proceeding')
    return dict(prior=prior, schedules=new)


def legacy(case):
    field, terms = inputs(case)
    flags, inspect = features(field, case['degree'])
    name, depth = LEGACY.route(POLICY['root'], flags)
    result = execute(name, field, terms)
    return dict(answer=result['answer'], work=result['work']+inspect+depth, strategy=name)


def stream(seed, order):
    return [e for i in range(1, ROUNDS+1) for e in window(seed, i, order)]


def compare(arm, cases):
    if arm == 'legacy':
        return [legacy(e['case']) for e in cases]
    # The directly programmed arms need no symbolic identity.
    sign = compile_pair(load(PAYLOAD)) if arm == 'adaptive' else -1
    scheduler = Scheduler(arm, sign)
    return [scheduler.process(e['case']) for e in cases]


def tally(cases, receipts):
    require(len(receipts) == len(cases) == SIZE*ROUNDS, 'incomplete stream')
    counts, charges, attempts = Counter(), Counter(), Counter()
    depths = {}
    for e, r in zip(cases, receipts, strict=True):
        case = e['case']
        n = len(monomials(case['degree']))
        require(check(case, r) == int(bool(e['witness'])) == int(bool(r['answer'])), 'bad answer')
        counts['work'] += r['work']
        counts['in_budget'] += int(r['work'] <= LIMIT*n*n)
        counts['solves'] += int(bool(r['answer']) and r['work'] <= LIMIT*n*n)
        counts[r.get('event', 'legacy')] += 1
        if 'charges' in r:
            charges.update(r['charges'])
        t = r.get('attempt')
        if t:
            attempts.update(t['charges'])
            counts['tried'] += 1
            if t['answer'] is not None:
                counts['successful'] += 1
                counts['from_repair'] += int(depths[t['key']] > 0)
                counts['changed'] += int(bool(t['edits']))
            else:
                counts[t['outcome']] += 1
                counts['failed_work'] += t['work']
        if r.get('saved') == 'saved':
            k = r['proposal']
            d = 1+depths[t['key']] if t and t['successor'] else 0
            depths[k] = d
            counts['max_repair_depth'] = max(counts['max_repair_depth'], d)
            counts['admissions'] += 1
            counts['inherited'] += int(bool(d))
    return dict(counts, charges=dict(charges), attempt_charges=dict(attempts),
                unique=len(depths), windows=[sum(r['work'] for r in receipts[i:i+SIZE])
                                           for i in range(0, len(cases), SIZE)])


def target(receipts):
    """Priority to the first admission of a repaired program later used successfully."""
    useful = set()
    options = []
    for i in reversed(range(len(receipts))):
        r = receipts[i]
        if r['saved'] == 'saved' and r['proposal'] in useful:
            options.append((int(not r['tape']), -(i+1), r['proposal']))
            useful.discard(r['proposal'])
        t = r['attempt']
        if t and t['answer'] is not None:
            useful.add(t['key'])
    if not options:
        return None
    _, neg, key = max(options)
    return [-neg, key]


def flatten(run):
    return [r for event in run.history for r in event['receipts']]


def clocks(cases, data):
    """Measure a whole stream from empty state. Independent audit and I/O excluded."""
    arms = ['cold', 'fixed', 'adaptive', 'direct', 'legacy']
    seconds = {arm: [] for arm in arms}
    for i in range(len(arms)):
        for k in arms[i:]+arms[:i]:
            start = time.perf_counter()
            got = compare(k, cases)
            elapsed = time.perf_counter()-start
            require(got == data[k], 'timing drift')
            seconds[k].append(elapsed)
            del got
    return seconds


def trial(seed, folder, tmp):
    run = SchedulingEngine.start(folder/'journal', settings(seed))
    sample = None
    for i in range(ROUNDS):
        if i == ROUNDS//2:
            sample = run.export()
            run = SchedulingEngine(folder/'journal')
        run.step()
        print('Window', i+1, run.status()['work'], flush=True)
    cases = stream(seed, 'mixed')
    fields = {canonical_field([symbols(p) for p in e['case']['field']]) for e in cases}
    require(len(fields) == len(cases) == ROUNDS*SIZE, 'duplicate public fields')
    primary = flatten(run)
    cut = target(primary)
    evidence, metrics = {}, {}
    intervention = dict(cut=cut)
    for order in ORDERS:
        entries = stream(seed, order)
        require(sorted(map(digest, entries)) == sorted(map(digest, cases)), 'order drift')
        data = {arm: compare(arm, entries) for arm in ('legacy', *ARMS)}
        require(data['adaptive'] == data['direct'], 'different direct lowering')
        if order == 'mixed':
            require(primary == data['adaptive'], 'restart changed execution')
            if cut:
                removed = run.fork(tmp/'withdraw', cut=cut)
                data['withdraw'] = flatten(removed)
                alt = data['withdraw']
                require(alt[:cut[0]-1] == primary[:cut[0]-1] and
                        alt[cut[0]-1]['saved'] == 'withdrawn', 'missed intervention')
                intervention.update(status=removed.status(),
                                    changed=sum(a != b for a, b in zip(alt[cut[0]:], primary[cut[0]:])),
                                    recovered=any(r['proposal'] == cut[1] and r['saved'] == 'saved'
                                                  for r in alt[cut[0]:]))
        metrics[order] = {a: tally(entries, records) for a, records in data.items()}
        evidence[order] = dict(entries=entries, runs=data)
    restored = run.fork(tmp/'restore')
    require(restored.head == run.head and restored.history == run.history, 'restoration drift')
    intervention['restored'] = restored.head
    # A transfer from the midpoint to a later problem, without its compiled cache.
    for e in cases[SIZE*(ROUNDS//2):]:
        example = e['case']
        solution = deploy(sample, example)
        if solution['result']['event'] == 'witness':
            break
    return (dict(catalog=run.export(), example_catalog=sample, case=example, solution=solution),
            run.status(), intervention, evidence, metrics)


def run(out, replay):
    lock = design()
    require(read(out/'lock.json') == lock, 'design changed')
    start = time.perf_counter()
    preflight = screen()
    if replay:
        require(read(out/'preflight.json') == preflight, 'preflight drift')
    else:
        write(out/'preflight.json', preflight)
        write(out/'seed.json', dict(lock=digest(lock), screen=digest(preflight),
                                    public=secrets.token_hex(16)))
    draw = read(out/'seed.json')
    require(draw['lock'] == digest(lock) and draw['screen'] == digest(preflight), 'unbound seed')
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        outputs, status, intervention, evidence, metrics = trial(
            draw['public'], tmp if replay else out, tmp)
        prices = preflight['prior']
        extra = prices['load']+prices['prove']+prices['lower']
        costs = {k: r['work'] for k, r in metrics['mixed'].items()}
        controls = ('cold', 'always', 'fixed', 'capped', 'legacy')
        best = min(controls, key=costs.get)
        projected = 50*(costs['adaptive']+extra)+prices['discovery']
        decision = dict(best=best, setup=extra, adaptive_50=projected, fixed_best_50=50*costs[best],
                        direct_50=50*costs['direct'],
                        feedback_gain=costs[best]-costs['adaptive'],
                        pass_feedback=(20*costs['adaptive'] <= 19*costs[best] and
                                       metrics['mixed']['adaptive']['solves'] >=
                                       max(metrics['mixed'][k]['solves'] for k in controls)),
                        pass_symbolic=20*projected <= 19*50*min(costs[best], costs['direct']))
        outputs['summary'] = dict(draw=draw, status=status, intervention=intervention, metrics=metrics,
                                  decision=decision, evidence=digest(evidence), catalog=digest(outputs['catalog']))
        for name, data in outputs.items():
            file = out/(name+'.json')
            if replay:
                require(encode(data) == file.read_bytes(), name+' drift')
            else:
                write(file, data)
        archive = out/'proofs.json.gz'
        if replay:
            require(gzip.decompress(archive.read_bytes()) == encode(evidence), 'proof drift')
            require(SchedulingEngine(out/'journal').head == status['head'], 'archive drift')
        else:
            with archive.open('xb') as f:
                f.write(gzip.compress(encode(evidence), mtime=0))
        print(costs, decision, flush=True)
        if not replay:
            elapsed = time.perf_counter()-start
            seconds = clocks(evidence['mixed']['entries'], evidence['mixed']['runs'])
            write(out/'clock.json', dict(study_s=elapsed, stream_s=seconds))
    require(lock == design(), 'source drift')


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
