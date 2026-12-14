"""Locked sequence of opportunity, development and conditional assessment."""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from statistics import mean
from time import perf_counter

from ..credit.environment import panel, sources
from ..credit.scoring import gate, rate
from ..credit.study import check_or_save, draw, screen
from ..language.engine import export
from ..language.environment import ROUNDS, assessment
from ..language.study import compare, entries, interval, measure, read, stream, write
from ..language.vm import evaluate
from ..library import digest, require
from .search import ARMS, Search

HERE = Path(__file__).resolve().parent
OUT = HERE/'results'
COUNTS = dict(opportunity=64, development=192, assessment=256)


def design():
    files = {'../credit/'+k: v for k, v in sources().items()}
    for k in ('__init__.py', 'PROTOCOL.md', 'search.py', 'study.py',
              '../credit/scoring.py', '../credit/study.py', '../language/study.py'):
        files[k] = sha256((HERE/k).read_bytes()).hexdigest()
    return dict(sources=files, counts=COUNTS, arms=list(ARMS))


def fit(root, stage):
    arms = {}
    record = dict(root=root, arms=arms)
    for a in ('BFM' if stage == 'opportunity' else ARMS):
        agent = Search(root, a)
        events, probes = [], []
        for g in range(1, ROUNDS+1):
            if a == 'M' and stage == 'opportunity' and g == 7:
                record['paths'] = []
                for mask in (range(16) if agent.call else [None]):
                    fork = deepcopy(agent)
                    e, f = fork.step(mask), fork.step()
                    cost = sum(r['work'] for r in events)+e['work']+f['work']
                    record['paths'].append(dict(mask=mask, cost=cost, champion=export(fork)))
            if a == 'D' and stage == 'development' and g < ROUNDS:
                fork = deepcopy(agent)
                fork.step(0 if agent.call else None)
                fork.step()
                probes.append(export(fork))
            events.append(agent.step())
        arms[a] = dict(events=events, probes=probes, snapshots=[export(agent)])
    return record


def score(rec, tape, stage):
    if stage == 'opportunity':
        return screen(rec, tape)
    root = rec['root']
    rows = (assessment(root, tape) if stage == 'assessment' else
            panel(root, 'validation', [tape, 'champion'], 2))
    scores = dict(root=root, tasks=rows)
    for a, block in rec['arms'].items():
        cost = sum(e['work'] for e in block['events'])
        scores[a] = measure(block['snapshots'][0], rows, cost, set())[0]
    if stage == 'development':
        block = rec['arms']['D']
        logs = scores['follow'] = []
        for i, e in enumerate(block['events']):
            tasks = panel(root, 'validation', [tape, i, 'probe'])
            programs = [p for pair in e['arms'] for p in pair]
            matched = evaluate(programs, tasks) if programs else []
            champions = []
            if i+1 < ROUNDS:
                code = block['events'][i+1]['pool'][0]
                hits = evaluate([code], rows)[0]['hits']
                champions.append(len({tuple(rows[j][:2]) for j, _ in hits}))
                champions.append(measure(block['probes'][i], rows, 0, set())[0]['solved'])
            logs.append(dict(matched=matched, champions=champions))
    return scores


def summary(folder, stage):
    if stage == 'opportunity':
        return gate(list(entries(folder/'scores.jsonl.gz')))
    totals, local, later = Counter(), [], []
    scores = {k: [] for k in ARMS}
    for fitrow, row in zip(entries(folder/'fit.jsonl.gz'), entries(folder/'scores.jsonl.gz'), strict=True):
        require(fitrow['root'] == row['root'], 'unpaired scores')
        for k in ARMS:
            scores[k].append(row[k])
        if stage == 'development':
            local_delta = next_delta = 0
            for e, block in zip(fitrow['arms']['D']['events'], row['follow'], strict=True):
                totals['choices'] += len(e['picks'])
                totals['replacements'] += sum(e['picks'])
                raw = block['matched']
                for k, x, y in zip(e['picks'], raw[::2], raw[1::2], strict=True):
                    local_delta += k*(len(y['hits'])-len(x['hits']))
                if block['champions']:
                    x, y = block['champions']
                    next_delta += x-y
            local.append(local_delta)
            later.append(next_delta)
    metrics = {a: dict(solved=sum(r['solved'] for r in scores[a]),
                       efficiency=mean(rate(r) for r in scores[a])) for a in ARMS}
    tests = {a: compare(list(map(rate, scores['D'])), list(map(rate, scores[a])),
                        metrics['D']['solved']-metrics[a]['solved']) for a in 'BFM'}
    diagnostics = {k: dict(net=sum(v), interval=interval(v)) for k, v in
                   [('local', local), ('next', later)] if v}
    return dict(metrics=metrics, pairs=len(scores['D']), tests=tests, diagnostics=diagnostics,
                totals=totals, passed=all(v['passed'] for v in tests.values()) and
                all(v['interval'][0] > 0 for v in diagnostics.values()))


def experiment(out, action):
    if action == 'lock':
        out.mkdir(exist_ok=True, parents=True)
        write(out/'lock.json', design())
        print(digest(design()))
        return
    replay = action == 'replay'
    require(read(out/'lock.json') == design(), 'protocol drift')
    parent = digest(design())
    for stage, count in COUNTS.items():
        folder = out/stage
        if not replay:
            folder.mkdir()
        draw_id = draw(folder/'seed.json', parent, replay)
        t = perf_counter()
        sealed = stream(folder/'fit.jsonl.gz', (fit(digest([draw_id, i]), stage)
                        for i in range(count)), replay)
        challenge = draw(folder/'evaluation.json', sealed, replay)
        reports = (score(x, challenge['seed'], stage) for x in entries(folder/'fit.jsonl.gz'))
        final = stream(folder/'scores.jsonl.gz', reports, replay)
        result = dict(**summary(folder, stage), draw=digest(draw_id),
                      evaluation=digest(challenge), scores=final)
        check_or_save(folder/'summary.json', result, replay)
        print(stage, result, round(perf_counter()-t, 2), flush=True)
        parent = digest(result)
        if not result['passed']:
            break
    for later in list(COUNTS)[list(COUNTS).index(stage)+1:]:
        require(not (out/later).exists(), 'unexpected later draw')
    check_or_save(out/'decision.json', dict(stage=stage, passed=result['passed'], result=parent), replay)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['lock', 'pilot', 'replay'])
    p.add_argument('--out', type=Path, default=OUT)
    args = p.parse_args()
    experiment(args.out, args.action)
