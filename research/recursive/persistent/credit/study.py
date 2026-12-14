"""Stage the opportunity screen, development and conditional assessment in order."""
import argparse
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import secrets
from time import perf_counter

from ..language.engine import export
from ..language.environment import CAP, ROUNDS
from ..language.study import entries, measure, read, stream, write
from ..library import digest, encode, require
from .environment import ARMS, HERE, OUT, panel, sources
from .scoring import evaluate_run, gate, rate, summarize
from .search import Search

COUNTS = dict(opportunity=64, development=192, assessment=256)


def design():
    files = sources()
    for name in ('PROTOCOL.md', 'study.py', 'scoring.py', 'run.py', '../language/study.py'):
        files[name] = sha256((HERE/name).read_bytes()).hexdigest()
    return dict(sources=files, counts=COUNTS, generations=ROUNDS, cap=CAP, arms=list(ARMS))


def fit(root, arms=ARMS):
    result = dict(root=root, arms={})
    for a in arms:
        job = Search(root, a)
        events, snapshots = [], [export(job)]
        for _ in range(ROUNDS):
            events.append(job.step())
            snapshots.append(export(job))
        result['arms'][a] = dict(events=events, snapshots=snapshots)
    return result


def branches(job):
    """All admissible next states with the comparison work still charged."""
    abstain = deepcopy(job)
    e = abstain.step(override=None)
    yield abstain, e
    for i in range(len(e['plans'])):
        branch = deepcopy(job)
        yield branch, branch.step(override=i)


def opportunities(root):
    baseline = fit(root, 'BFM')
    job = Search(root, 'M')
    paid = sum(job.step()['work'] for _ in range(ROUNDS-3))
    paths = []
    for sixth, a in branches(job):
        for seventh, b in branches(sixth):
            c = seventh.step()
            paths.append(dict(picks=[a['pick'], b['pick']], cost=paid+a['work']+b['work']+c['work'],
                              champion=export(seventh), hashes=[digest(e) for e in (a, b, c)]))
    prefix = baseline['arms']['M']['events']
    require([digest(e) for e in prefix[-3:]] in [v['hashes'] for v in paths], 'lost M path')
    return dict(**baseline, paths=paths)


def screen(record, tape):
    root = record['root']
    rows = panel(root, 'validation', [tape, 'snapshot'], 2)
    data = dict(root=root, tasks=rows)
    for a, part in record['arms'].items():
        cost = sum(e['work'] for e in part['events'])
        data[a] = measure(part['snapshots'][-1], rows, cost, set())[0]
    data['paths'] = [measure(path['champion'], rows, path['cost'], set())[0]
                     for path in record['paths']]
    data['oracle'] = max(data['paths'], key=rate)
    return data


def check_or_save(path, data, replay):
    if replay:
        require(path.read_bytes() == encode(data), 'changed '+path.name)
    else:
        write(path, data)


def draw(path, parent, replay):
    if not replay:
        write(path, dict(parent=parent, seed=secrets.token_hex(16)))
    obj = read(path)
    require(obj['parent'] == parent, 'unbound draw')
    return obj


def stage(out, name, parent, replay):
    folder = out/name
    if not replay:
        folder.mkdir()
    draw_id = draw(folder/'seed.json', parent, replay)
    build = opportunities if name == 'opportunity' else fit
    score = screen if name == 'opportunity' else lambda rec, tape: evaluate_run(rec, tape, name)
    t0 = perf_counter()
    records = (build(digest([name, draw_id, i])) for i in range(COUNTS[name]))
    seal = stream(folder/'fit.jsonl.gz', records, replay)
    t1 = perf_counter()
    print(name, 'sealed', seal, flush=True)
    check = draw(folder/'evaluation.json', seal, replay)
    outcomes = (score(rec, check['seed']) for rec in entries(folder/'fit.jsonl.gz'))
    evaluated = stream(folder/'scores.jsonl.gz', outcomes, replay)
    t2 = perf_counter()
    metrics = (gate(list(entries(folder/'scores.jsonl.gz'))) if name == 'opportunity'
               else summarize(folder, name))
    require(metrics['pairs'] == COUNTS[name], 'wrong number of runs')
    result = dict(**metrics, draw=digest(draw_id), evaluation=digest(check), scores=evaluated)
    check_or_save(folder/'summary.json', result, replay)
    if not replay:
        write(folder/'timing.json', dict(search_seconds=t1-t0, validation_seconds=t2-t1))
    print(name, metrics if name == 'opportunity' else
          dict(passed=result['passed'], prediction=result['prediction'],
               final={a: v[-1]['solved'] for a, v in result['curves'].items()}), flush=True)
    return result


def experiment(out, action):
    if action == 'lock':
        out.mkdir(exist_ok=True, parents=True)
        write(out/'lock.json', design())
        print('Frozen', digest(design()))
        return
    require(read(out/'lock.json') == design(), 'changed protocol')
    replay = action == 'replay'
    parent = digest(design())
    for name in COUNTS:
        result = stage(out, name, parent, replay)
        parent = digest(result)
        if not result['passed']:
            for later in list(COUNTS)[list(COUNTS).index(name)+1:]:
                require(not (out/later).exists(), 'unexpected draw after failed gate')
            break
    decision = dict(last_stage=name, result=parent, passed=result['passed'])
    check_or_save(out/'decision.json', decision, replay)
    print('Decision', decision)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['lock', 'pilot', 'replay'])
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    experiment(args.out, args.action)
