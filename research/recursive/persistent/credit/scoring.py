"""Prospective prediction checks and paired end-to-end decisions."""
from collections import Counter
from random import Random
from statistics import mean

from ..language.algebra import LIMIT
from ..language.environment import ROUNDS, assessment, seed
from ..language.study import compare, entries, interval, measure
from ..language.vm import evaluate
from ..library import digest, require
from .environment import ARMS, panel
from .search import descendant, effects, top


def follow(root, tape, event, next_event):
    """Replay the actual next generation's carriers, substituting the donor span."""
    g = event['generation']+1
    plans = event['plans']
    logs = []
    for j in range(4):
        tasks = panel(root, 'validation', [tape, 'transfer', g, j])
        programs = []
        for plan in plans:
            if j < 2:
                parent, at = plan['parent'], plan['at']
            else:
                rng = Random(seed(root, g, 'move', j))
                parent = rng.choice(event['pool'])
                at = min(rng.randrange(len(parent)+1), LIMIT-len(plan['word']))
            for k in ('word', 'copy'):
                programs.append(descendant(parent, at, plan[k], seed(root, g, 'use', j)))
        if event['pick'] is not None:
            require(programs[event['pick']*2] == next_event['programs'][12+j],
                    'different deployed descendant')
        results = evaluate(programs, tasks) if programs else []
        logs.append(dict(tasks=digest(tasks), programs=programs, results=results))
    return logs


def evaluate_run(record, tape, stage):
    root = record['root']
    tasks = (panel(root, 'validation', [tape, 'snapshot'], 2) if stage == 'development'
             else assessment(root, tape))
    data = dict(root=root, tasks=tasks, arms={})
    for arm, part in record['arms'].items():
        cost, known = 0, set()
        scores, transfers = [], []
        events = part['events']
        for g, doc in enumerate(part['snapshots']):
            if g:
                cost += events[g-1]['work']
            score, pairs = measure(doc, tasks, cost, known)
            scores.append(score)
            known.update(pairs)
        if stage == 'development' and arm in ('D', 'R'):
            transfers = [follow(root, tape, e, n) for e, n in zip(events, events[1:])]
        data['arms'][arm] = dict(scores=scores, transfers=transfers)
    return data


def prediction(events, transfers):
    totals = Counter()
    for e, deployments in zip(events[:-1], transfers, strict=True):
        choice = e['pick']
        if not e['plans']:
            continue
        totals['opportunities'] += 1
        totals['taken'] += int(choice is not None)
        if choice is not None:
            totals['credited'] += e['values'][choice][0]
        picks = dict(actual=choice, first=0, raw=top(e['values'], 1),
                     direct=top(e['values'], 0))
        for j, both in enumerate(deployments):
            records = both['results']
            for tag, i in picks.items():
                if i is None:
                    continue
                delta, _, added, lost = effects(records[2*i:2*i+2])
                totals[tag] += delta
                if tag == 'actual':
                    totals['added'] += added
                    totals['lost'] += lost
                    totals['site' if j < 2 else 'moved'] += delta
    return totals


def prediction_summary(rows):
    counts = Counter()
    for row in rows:
        counts.update(row)
    result = dict(totals=dict(counts))
    for ref in ('copy', 'first', 'raw', 'direct', 'site', 'moved'):
        diffs = [r[ref] if ref in ('site', 'moved') else r['actual']-r[ref] for r in rows]
        result[ref] = dict(delta=mean(diffs), interval=interval(diffs))
    result['passed'] = all(result[ref]['interval'][0] > 0 for ref in ('copy', 'first'))
    return result


def rate(row):
    return row['solved']*1e6/row['total']


def gate(rows):
    metrics = {}
    for label in ('B', 'F', 'M', 'oracle'):
        scores = [v[label] for v in rows]
        metrics[label] = dict(solved=sum(v['solved'] for v in scores),
                              efficiency=mean(rate(v) for v in scores))
    best = max(('B', 'F', 'M'), key=lambda k: metrics[k]['efficiency'])
    baseline, oracle = metrics[best], metrics['oracle']
    return dict(metrics=metrics, pairs=len(rows), best=best,
                paths=sum(len(v['paths']) for v in rows),
                relative=oracle['efficiency']/baseline['efficiency']-1 if baseline['efficiency'] else None,
                passed=oracle['efficiency'] >= 1.05*baseline['efficiency'] > 0 and
                oracle['solved'] >= baseline['solved'])


def summarize(out, stage):
    curves = {a: [Counter() for _ in range(ROUNDS+1)] for a in ARMS}
    rates, solves, actions = ({a: [] for a in ARMS}, {a: [] for a in ARMS},
                              {a: Counter() for a in ARMS})
    preds = {'D': [], 'R': []}
    fits, tests = entries(out/'fit.jsonl.gz'), entries(out/'scores.jsonl.gz')
    for fit, test in zip(fits, tests, strict=True):
        require(fit['root'] == test['root'], 'unpaired results')
        for a in ARMS:
            part, measured = fit['arms'][a], test['arms'][a]
            events, counts = part['events'], actions[a]
            for g, row in enumerate(measured['scores']):
                cell = curves[a][g]
                cell['solved'] += row['solved']
                cell['work'] += row['total']
                cell['efficiency'] += rate(row)
                cell['fresh'] += row['fresh']
                if g == ROUNDS:
                    rates[a].append(rate(row))
                    solves[a].append(row['solved'])
            for e in events:
                counts['edits'] += int(e['before'] != e['after'])
                counts['deployed'] += int(bool(e['used']))
                counts['comparisons_work'] += e['charges'].get('comparisons', 0)
                counts['training_work'] += e['work']
                counts['peak'] = max(counts['peak'], e['work'])
                counts['plans'] += len(e['plans'])
                counts['identical'] += sum(p['word'] == p['copy'] for p in e['plans'])
                if a == 'R':
                    counts['different'] += int(e['pick'] != top(e['values'], 0))
            depths = {}
            for key, body in part['snapshots'][-1]['library']['definitions']:
                depth = 1+max((depths[t[0]] for t in body['tokens'] if type(t) is list), default=0)
                depths[key] = depth
                counts['admitted'] += 1
                counts['nested'] += int(depth > 1)
                counts['depth'] = max(counts['depth'], depth)
            if measured['transfers']:
                preds[a].append(prediction(events, measured['transfers']))
    n = len(rates['B'])
    for curve in curves.values():
        for cell in curve:
            cell['efficiency'] /= n
    contrasts = {}
    for a, b in [('D', k) for k in 'BFMIH']+[('R', 'D'), ('R', 'B'), ('M', 'F')]:
        diff = [x-y for x, y in zip(solves[a], solves[b])]
        contrasts[a+'-'+b] = dict(**compare(rates[a], rates[b], mean(diff)),
                                  coverage=mean(diff), coverage_interval=interval(diff),
                                  wins=sum(x > 0 for x in diff), ties=diff.count(0),
                                  losses=sum(x < 0 for x in diff))
    validation = {k: prediction_summary(v) for k, v in preds.items() if v}
    end_to_end = (all(contrasts['D-'+k]['passed'] for k in 'BFM') and
                  all(contrasts['D-'+k]['difference'] > 0 for k in 'IH'))
    passed = end_to_end and (stage == 'assessment' or validation['D']['passed'])
    return dict(pairs=n, curves=curves, activity=actions, contrasts=contrasts,
                prediction=validation, end_to_end=end_to_end, passed=passed)
