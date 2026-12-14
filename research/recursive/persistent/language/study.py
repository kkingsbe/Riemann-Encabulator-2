"""Sealed paired comparison. Practice finishes for all arms before assessment starts."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
from math import fsum
from pathlib import Path
from random import Random
import secrets
from statistics import mean
from time import perf_counter

from ..library import digest, encode, require
from .engine import deploy, export
from .environment import ARMS, CAP, HERE, OUT, ROUNDS, assessment, bill, sources
from .search import ADMIT, Search

N = 256


def write(path, obj):
    with path.open('xb') as f:
        f.write(encode(obj))


def read(path):
    return json.loads(path.read_bytes())


def design():
    files = sources()
    for name in ('study.py', 'PROTOCOL.md', 'run.py'):
        files[name] = sha256((HERE/name).read_bytes()).hexdigest()
    return dict(sources=files, arms=list(ARMS), pairs=N, cap=CAP, generations=ROUNDS)


def changed(e):
    if not e['slate']:
        return False
    return any(e['slate']['scores'][i][0] for i in set(e['picks']) ^ set(e['frozen']))


def screen():
    stats = Counter()
    for i in range(12):
        for arm in 'BCD':
            job = Search(str(i), arm)
            for _ in range(ROUNDS):
                e = job.step()
                if arm == 'B':
                    stats['long'] += sum(len(v) > 8 for v in e['programs'])
                if arm == 'C' and e['slate']:
                    scores = [v[0] for v in e['slate']['scores']]
                    stats['best'] += sum(sorted(scores, reverse=True)[:ADMIT])
                    stats['fixed'] += sum(scores[j] for j in e['picks'])
                if arm == 'D':
                    stats['changes'] += int(changed(e))
            if arm == 'D':
                stats['nested'] += sum(d > 1 for d in job.lib.depths.values())
    return dict(stats)


def lock(out):
    out.mkdir(exist_ok=True, parents=True)
    check = screen()
    print('Practice screen', check, flush=True)
    require(check['best']*100 >= check['fixed']*105 > 0 and
            all(check[k] for k in ['changes', 'long', 'nested']), 'screen failed')
    write(out/'lock.json', dict(**design(), screen=check))


def fit(root):
    record = dict(root=root, arms={})
    for arm in ARMS:
        s = Search(root, arm)
        events, snapshots = [], [export(s)]
        for _ in range(ROUNDS):
            events.append(s.step())
            snapshots.append(export(s))
        record['arms'][arm] = dict(events=events, snapshots=snapshots)
    return record


def measure(doc, tasks, cost, known):
    result = deploy(doc, tasks)
    hits = result['result']['hits']
    pairs = {tuple(tasks[i][:2]) for i, _ in hits}
    expense = result['load']+bill([result['code']], tasks, [result['result']])
    return dict(result=result, solved=len(pairs), fresh=len(pairs-known),
                assessment=expense, total=cost+expense), pairs


def test(record, audit_seed):
    root = record['root']
    tasks = assessment(root, audit_seed)
    data = dict(root=root, tasks=tasks, arms={})
    for arm, part in record['arms'].items():
        cost, known = 0, set()
        rows = data['arms'][arm] = []
        for g, doc in enumerate(part['snapshots']):
            if g:
                cost += part['events'][g-1]['work']
            row, pairs = measure(doc, tasks, cost, known)
            known.update(pairs)
            rows.append(row)
    return data


def entries(path):
    with gzip.open(path, 'rb') as f:
        for line in f:
            yield json.loads(line)


def stream(path, items, replay):
    h = sha256()
    if replay:
        with gzip.open(path, 'rb') as f:
            for item in items:
                data = encode(item)
                require(f.readline() == data, 'regeneration differs in '+path.name)
                h.update(data)
            require(not f.read(1), 'surplus record')
    else:
        with gzip.GzipFile(path, 'xb', compresslevel=4, mtime=0) as f:
            for item in items:
                data = encode(item)
                f.write(data)
                h.update(data)
    return h.hexdigest()


def interval(differences):
    rng = Random(17093)
    n = len(differences)
    means = sorted(fsum(rng.choices(differences, k=n))/n for _ in range(5000))
    return [means[125], means[4874]]


def compare(d, c, coverage):
    delta = [a-b for a, b in zip(d, c, strict=True)]
    ci = interval(delta)
    return dict(difference=mean(delta), relative=mean(d)/mean(c)-1 if mean(c) else None,
                interval=ci, passed=ci[0] > 0 and mean(d) >= mean(c)*1.05 and coverage >= 0)


def summary(out):
    results, rates, covers = {}, {}, {}
    counters = {a: Counter() for a in ARMS}
    metrics = {a: [Counter() for _ in range(ROUNDS+1)] for a in ARMS}
    trace = Counter()
    for rec, tests in zip(entries(out/'fit.jsonl.gz'), entries(out/'test.jsonl.gz'), strict=True):
        require(rec['root'] == tests['root'], 'unpaired')
        d, c = [rec['arms'][a] for a in 'DC']
        trace['pairs'] += 1
        trace['different_library'] += int(d['events'][-1]['vocabulary'] != c['events'][-1]['vocabulary'])
        trace['different_final_solver'] += int(d['events'][-1]['pool'][0] != c['events'][-1]['pool'][0])
        trace['any_admission_change'] += int(any(changed(e) for e in d['events']))
        trace['any_edit'] += int(any(e['before'] != e['after'] for e in d['events']))
        for arm, block in rec['arms'].items():
            stats, depths = counters[arm], {}
            shadow = 0
            for g, row in enumerate(tests['arms'][arm]):
                work = 0
                if g:
                    e = block['events'][g-1]
                    work = e['work']
                    shadow += e['charges'].get('meta', 0)
                    stats['peak'] = max(stats['peak'], work)
                    stats['long_programs'] += sum(len(x) > 8 for x in e['programs'])
                    stats['calls'] += e['charges'].get('calls', 0)
                    stats['choice'] += int(len(e['proposals']) > ADMIT)
                    stats['edits'] += int(e['before'] != e['after'])
                    stats['changed_picks'] += int(set(e['picks']) != set(e['frozen']))
                    stats['changed_admissions'] += int(changed(e))
                    stats['training_work'] += work
                    stats['shadow_work'] += shadow if g == ROUNDS and arm == 'C' else 0
                m = metrics[arm][g]
                expense, k = row['total'], row['solved']
                m['solved'] += k
                m['hits'] += len(row['result']['result']['hits'])
                m['work'] += expense
                m['efficiency'] += k*1e6/expense
                m['fresh'] += row['fresh']
                m['marginal'] += row['fresh']*1e6/(work+row['assessment'])
                if g == ROUNDS:
                    rates.setdefault(arm, []).append(k*1e6/expense)
                    covers.setdefault(arm, []).append(k)
                    if arm == 'C':
                        rates.setdefault('fixed_free', []).append(k*1e6/(expense-shadow))
            for key, body in block['snapshots'][-1]['library']['definitions']:
                levels = [depths[t[0]] for t in body['tokens'] if type(t) is list]
                depths[key] = 1+max(levels, default=0)
                stats['instructions'] += 1
                stats['nested'] += int(bool(levels))
                stats['depth'] = max(stats['depth'], depths[key])
    n = trace['pairs']
    for arm in ARMS:
        curve = [dict(m, efficiency=m['efficiency']/n, marginal=m['marginal']/n)
                 for m in metrics[arm]]
        first = [curve[t]['efficiency']-curve[t-1]['efficiency'] for t in range(2, ROUNDS+1)]
        results[arm] = dict(curve=curve, first=first, second=[v-u for u, v in zip(first, first[1:])],
                            activity=dict(counters[arm]))
    gains = [d-c for d, c in zip(covers['D'], covers['C'])]
    return dict(arms=results, trace=dict(trace), coverage=dict(delta=mean(gains),
                interval=interval(gains), wins=sum(x > 0 for x in gains),
                ties=gains.count(0), losses=sum(x < 0 for x in gains)),
                primary=compare(rates['D'], rates['C'], mean(gains)),
                sensitivity=compare(rates['D'], rates['fixed_free'], mean(gains)))


def experiment(out, replay):
    contract = read(out/'lock.json')
    require(contract == dict(**design(), screen=screen()), 'protocol drift')
    if not replay:
        write(out/'seed.json', dict(lock=digest(contract), seed=secrets.token_hex(16)))
    draw = read(out/'seed.json')
    require(draw['lock'] == digest(contract), 'changed draw')
    start = perf_counter()
    records = (fit(digest([draw, i])) for i in range(N))
    seal = stream(out/'fit.jsonl.gz', records, replay)
    fitted = perf_counter()
    print('Training seal', seal, flush=True)
    if not replay:
        write(out/'held.json', dict(fit=seal, seed=secrets.token_hex(16)))
    challenge = read(out/'held.json')
    require(challenge['fit'] == seal, 'training archive changed')
    assessments = (test(rec, challenge['seed']) for rec in entries(out/'fit.jsonl.gz'))
    check = stream(out/'test.jsonl.gz', assessments, replay)
    end = perf_counter()
    result = dict(**summary(out), held=digest(challenge), test=check)
    if replay:
        require(encode(result) == (out/'summary.json').read_bytes(), 'score drift')
    else:
        write(out/'summary.json', result)
        write(out/'timing.json', dict(fit_seconds=fitted-start, test_seconds=end-fitted))
    print('Replayed' if replay else 'Measured', result['primary'], result['trace'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['lock', 'pilot', 'replay'])
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    if args.action == 'lock':
        lock(args.out)
    else:
        experiment(args.out, args.action == 'replay')
