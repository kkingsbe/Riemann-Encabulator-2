"""Predeclared comparisons on whole theories. No resampling of individual cells."""
from collections import Counter
from random import Random

from .engine import ARMS, CONTROLS, CYCLES
from ..library import require

FAMILIES = ('pairs', 'mixed')


def behavior(events):
    questions = [q for e in events for q in e['questions']]
    active = [e for e in events if e['paper']]
    selected = [next(q['goal'] for q in e['questions'] if 'scheduled' in q['reasons'])
                for e in active]
    original = [q['goal'] for q in events[0]['questions']]
    sizes = [len(e['tests']) for e in active]
    causes = Counter(k for q in questions for k in q['reasons'])
    revised = sum(e['chosen'] != e['tests'][0][0] for e in active)
    return dict(pivots=sum(a != b for a, b in zip(selected, selected[1:])),
                late=sum(goal not in original for goal in selected), changed=revised,
                questions=len(questions), rejected=sum('scheduled' not in q['reasons'] for q in questions),
                publications=len(active), varied=len(set(sizes)) > 1, sizes=sizes,
                reasons=dict(causes))


def compare(rows, repeat):
    vals = [[row['arms'][key]['new'] for key in ARMS] for row in rows]
    totals = {m:sum(col) for m, col in zip(ARMS, zip(*vals), strict=True)}
    leader = max(CONTROLS, key=totals.get)
    n, k = len(rows), len(CONTROLS)
    adaptive = totals['auto']
    best = totals[leader]
    require(best > 0, 'no baseline discoveries')
    wins = sum(r['arms']['auto']['new'] > r['arms'][leader]['new'] for r in rows)
    ties = sum(r['arms']['auto']['new'] == r['arms'][leader]['new'] for r in rows)
    hindsight = sum(max(v[1:k+1]) for v in vals)
    result = dict(leader=leader, gain=adaptive/best-1, advantage=adaptive-best,
                  totals=totals, hindsight=hindsight, wins=wins, ties=ties, n=n,
                  per_theory=[sum((a[0]-a[ARMS.index(m)])/max(1, b['room'])
                                  for a, b in zip(vals, rows))/n for m in CONTROLS])
    if repeat:
        rng = Random(920173)
        gains = []
        for _ in range(repeat):
            sums = list(map(sum, zip(*rng.choices(vals, k=n))))
            gains.append(sums[0]/max(sums[1:k+1])-1)
        gains.sort()
        result['interval'] = [gains[repeat//80], gains[-1-repeat//80]]
    return result


def summarize(data, stage):
    report = {}
    for family in FAMILIES:
        rows = [r for r in data if r['family'] == family]
        n = len(rows)
        group = report[family] = dict(n=n, room=sum(r['room'] for r in rows))
        if stage == 'screen':
            best = max(sum(r['arms'][m]['new'] for r in rows) for m in CONTROLS)
            group.update(best=best, optimistic=group['room']/max(1, best)-1)
            group['passed'] = best > 0 and group['optimistic'] >= .1
            continue
        metrics = compare(rows, 8000 if stage == 'assessment' else 0)
        logs = [r['behavior'] for r in rows]
        mechanism = dict(
            sustained=sum(e['publications'] >= 5 and e['pivots'] >= 2 and e['rejected'] > 0
                          for e in logs),
            novel=sum(e['late'] > 0 for e in logs),
            flexible=sum(e['varied'] for e in logs),
            revised=sum(e['changed'] > 0 for e in logs))
        checks = dict(effect=metrics['gain'] >= .05, sustained=10*mechanism['sustained'] >= 9*n,
                      novel=2*mechanism['novel'] >= n, flexible=2*mechanism['flexible'] >= n,
                      revised=2*mechanism['revised'] >= n)
        if stage == 'assessment':
            checks['uncertainty'] = metrics['interval'][0] > 0
        usefulness = {m:sum(r['arms'][m]['useful'] for r in rows) for m in ARMS}
        group.update(metrics=metrics, mechanism=mechanism, useful=usefulness, checks=checks,
                     passed=all(checks.values()))
    report['passed'] = all(report[f]['passed'] for f in FAMILIES)
    return report
