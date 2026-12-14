"""Whole-network paired comparisons. Never resample correlated status changes."""
from random import Random

from .problem import QUESTIONS
from .trial import ARMS, CONTROLS, SEGMENTS


def contrast(rows, names, repeat=4000):
    totals = {m:sum(r[m] for r in rows) for m in names}
    others = [m for m in names if m != 'learn']
    leader = min(others, key=totals.get)
    oracle = sum(min(r[m] for m in others) for r in rows)
    pct = lambda cost: 1-totals['learn']/cost
    report = dict(totals=totals, leader=leader, saving=pct(totals[leader]), oracle=pct(oracle),
                  wins=sum(r['learn'] < r[leader] for r in rows),
                  oracle_wins=sum(r['learn'] < min(r[m] for m in others) for r in rows))
    if repeat:
        rng = Random(74351)
        ratios = []
        for _ in range(repeat):
            sample = rng.choices(rows, k=len(rows))
            reference = min(sum(r[m] for r in sample) for m in others)
            ratios.append(1-sum(r['learn'] for r in sample)/reference)
        ratios.sort()
        report['interval'] = [ratios[repeat//80], ratios[-1-repeat//80]]
    return report


def opportunity(rows):
    # Grant the hypothetical optimizer a free solution after the common
    # setup. Keep the exact checking bill and the costs that cannot go away.
    out = {}
    for key in CONTROLS:
        total = sum(r['results'][key]['cost'] for r in rows)
        required = sum(sum(r['results'][key]['ledger'][phase] for phase in
                           ('setup', 'proposal', 'proof_setup', 'proof', 'answer', 'export'))
                       for r in rows)
        out[key] = dict(total=total, required=required, optimistic_saving=1-required/total)
    return dict(controls=out, passed=min(x['optimistic_saving'] for x in out.values()) >= .10)


def score(rows, times):
    metrics = {}
    for order in ('mixed', 'grouped'):
        group = [r for r in rows if r['order'] == order]
        records = [r['results'] for r in group]
        clocks = [t['arms'] for t in times if t['order'] == order]
        report = {kind:contrast([{m:t[m][kind] for m in ARMS} for t in clocks],
                                ARMS, 4000 if kind == 'wall' else 0) for kind in ('wall', 'cpu')}
        work = contrast([{m:t[m]['cost'] for m in ARMS} for t in records], ARMS)
        # Extra challenge. Waive all checkpoint charges for every comparator.
        waived = [{m:v['cost']-sum(v['ledger'][key] for key in ('serialize', 'digest', 'load'))
                   *int(m != 'learn') for m, v in t.items()} for t in records]
        prefix = []
        for j in range(QUESTIONS):
            totals = {m:sum(t[m]['curve'][j] for t in records) for m in ARMS}
            key = min(CONTROLS, key=totals.get)
            prefix.append([j+1, key, totals[key], totals['learn']])
        last = max((j for j, _, price, learned in prefix if learned >= price), default=0)
        ledger = {k:sum(t['learn']['ledger'].get(k, 0) for t in records)
                  for k in sorted({s for t in records for s in t['learn']['ledger']})}
        checks = dict(work=work['saving'] >= .05 and work['interval'][0] > 0,
                      wall=report['wall']['saving'] > 0, cpu=report['cpu']['saving'] > 0,
                      waiver=contrast(waived, ARMS, 0)['saving'] > 0)
        metrics[order] = dict(n=len(group), solved=sum(r['positives'] for r in group),
                              checks=checks, work=work, waiver=contrast(waived, ARMS, 0),
                              sustained_from=last+1 if last < QUESTIONS else None,
                              prefixes=[prefix[i-1] for i in SEGMENTS], ledger=ledger, **report)
    return dict(passed=all(all(r['checks'].values()) for r in metrics.values()), **metrics)
