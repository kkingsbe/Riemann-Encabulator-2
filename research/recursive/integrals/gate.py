"""Preflight only. Bound two discovery opportunities without training a lineage."""
from collections import Counter
from math import comb
from .fields import GROUPS, canonical, require
from .language import OPS, flatten, trials
from .panel import METHODS, cost, restrict, score

LIMITS = dict(templates=4, positive=30, effect_percent=5, probability_points=5, sweeps=100)


def ordered(scores, keys):
    return min(keys, key=lambda k: (scores[k]['work'], -scores[k]['solves'], k))


def better(a, b):
    return (100*a['work'] <= (100-LIMITS['effect_percent'])*b['work']
            and a['solves'] >= b['solves'])


def ceiling(total, useful, draws):
    """Best possible gain over uniform sampling of distinct methods, in probability."""
    draws = min(total, draws)
    return comb(total-useful, draws)/comb(total, draws) if useful else 0.0


def sizes(specs):
    best = {}
    for sig, size in specs.values():
        best[sig] = min(size, best.get(sig, size))
    return best


def neighbors(reg, key):
    return [reg.admit(op, (p, key)) for p in reg.base if p != key for op in OPS]


def analyze(rows, cap, reg, specs, shortest):
    methods = {k: score(rows, [r['full'][k]['work'] for r in rows]) for k in METHODS}
    allowed = [key for key, (sig, n) in specs.items() if n <= 2*cap-1]
    by_type = {}
    best_each = [min(row['full'][m]['work'] for m in METHODS) for row in rows]
    scores = {}
    for key in allowed:
        sig, length = specs[key]
        if (sig, length) not in by_type:
            costs = [cost(row, sig, length) for row in rows]
            best_each = list(map(min, best_each, costs))
            by_type[sig, length] = score(rows, costs)
        scores[key] = by_type[sig, length]
    fixed = dict(methods, **{flatten(reg, k): scores[k] for k in reg.base})
    pick = ordered(fixed, fixed)
    # Optimistic conventional comparator, scored on this same public panel.
    greedy = ordered(scores, reg.base)
    while specs[greedy][1] < 2*cap-1:
        step = ordered(scores, neighbors(reg, greedy))
        if scores[step]['work'] >= scores[greedy]['work']:
            break
        greedy = step
    incumbent = min((fixed[pick], scores[greedy]), key=lambda z: (z['work'], -z['solves']))
    winner = ordered(scores, allowed)
    best = scores[winner]
    useful = {k for k in allowed if better(scores[k], incumbent)}
    distinct = {specs[k][0] for k in allowed}
    feasible = {specs[k][0] for k in useful}
    wins = Counter(row['case']['family'] for row in rows if row['exists'])
    positives = sum(wins.values())
    # A simple scalar headroom figure can mask a solve deficit, so require a witness.
    report = dict(fields=len(rows), positives=positives, families=dict(wins), controls=fixed,
                  strongest_fixed=pick, greedy=dict(program=flatten(reg, greedy), **scores[greedy]),
                  benchmark=incumbent, optimum=dict(program=flatten(reg, winner), **best),
                  oracle=score(rows, best_each), expressions=len(allowed), distinct=len(distinct),
                  useful=len(feasible), execution_headroom=1-best['work']/incumbent['work'],
                  saturated=any(methods[m]['solves'] == positives for m in METHODS),
                  reach=positives >= LIMITS['positive'] and len(wins) >= LIMITS['templates'],
                  evidence_probes=sum(len(row['probes']) for row in rows))
    return report, {k for k in useful if specs[k][1] == shortest[specs[k][0]]}, scores


def price_search(rows, choices, specs, reg):
    """Cold development per round. Cache full and equal restricted solves per field."""
    bill = Counter()
    for key in choices:
        bill['registration'] += len(canonical(reg.entries[key])) + specs[key][1]
    for row in rows:
        case = row['case']
        bill['full'] += row['full']['peel']['work']
        seen = {(1 << row['n'])-1}
        for key in choices:
            sig, size = specs[key]
            mask = restrict(case['degree'], bool(case['known']), sig[case['degree']-4])
            bill['selectors'] += size*row['n'] + 1
            if mask not in seen:
                bill['restricted'] += row['probes'][str(mask)]['work']
                seen.add(mask)
    return bill


def diagnose(panels, reg, specs):
    shortest = sizes(specs)
    info, useful, scores = {}, {}, {}
    for name in GROUPS:
        info[name], useful[name], scores[name] = analyze(
            panels[name], 1+int(name[-1]), reg, specs, shortest)
    first = trials(reg, reg.base)
    # No fitted winner. Every possible two-leaf seed is given the benefit of the doubt.
    eligible = [a for a in first if shortest[specs[a][0]] == 3]
    links = {}
    for j in (2, 3):
        qualifying = useful['dev'+str(j)] & useful['check'+str(j)]
        options = {sig for sig, n in specs.values() if n == 2*j+1 and shortest[sig] == n}
        hits = {specs[key][0] for key in qualifying if specs[key][1] == 2*j+1}
        bound = ceiling(len(options), len(hits), 12)
        links[str(j)] = dict(new_behaviors=len(options), useful_on_both=len(hits),
                             maximum_gain_over_random=bound)
    # Cost every allowable parent even if the panels already fail a different gate.
    stage1 = price_search(panels['dev1'], first, specs, reg)
    terminal = info['check3']['benchmark']['work']
    fixed = info['check3']['controls'][info['check3']['strongest_fixed']]['work']
    cap = LIMITS['sweeps']
    b_good = useful['dev2'] & useful['check2']
    c_good = useful['dev3'] & useful['check3']
    counts = Counter()
    floor = None
    best = None
    payers = 0
    for a in eligible:
        second = neighbors(reg, a)
        stage2 = price_search(panels['dev2'], second, specs, reg)
        for b in second:
            if shortest[specs[b][0]] != 5:
                continue
            counts['A_to_B'] += 1
            counts['useful_B'] += int(b in b_good)
            third = neighbors(reg, b)
            price = stage1 + stage2 + price_search(panels['dev3'], third, specs, reg)
            overhead = sum(price.values())
            floor = overhead if floor is None else min(floor, overhead)
            for c in third:
                if shortest[specs[c][0]] != 7:
                    continue
                counts['A_to_B_to_C'] += 1
                counts['useful_C'] += int(c in c_good)
                counts['both'] += int(c in c_good and b in b_good)
                # One validating load into a fresh process, then 100 deployments.
                load = sum(len(canonical(reg.entries[k])) + specs[k][1] for k in (a, b, c))
                execute = scores['check3'][c]['work']
                total = overhead + load + cap*execute
                if best is None or total < best['total']:
                    saving = fixed-execute
                    best = dict(keys=[a, b, c], programs=[flatten(reg, k) for k in (a, b, c)],
                                costs=dict(price), synthesis=overhead, load=load, execution=execute,
                                total=total, break_even=(overhead+load)/saving if saving > 0 else None)
                if 2*(overhead+load) <= cap*(min(terminal, fixed)-execute):
                    payers += 1
                    counts['qualified'] += int(c in c_good and b in b_good)
    require(floor is not None and best is not None, 'empty lineage envelope')
    checks = dict(reach=all(p['reach'] for p in info.values()),
                  unsaturated=all(not info[g]['saturated'] for g in GROUPS if g != 'dev1'),
                  opportunity=all(info[g]['useful'] > 0 for g in GROUPS if g != 'dev1'),
                  discovery=all(z['maximum_gain_over_random']*100 >= LIMITS['probability_points']
                                for z in links.values()),
                  linked=counts['both'] > 0, payback=payers > 0,
                  same_lineage=counts['qualified'] > 0)
    return dict(limits=LIMITS, groups=info, links=links,
                chains={k: counts[k] for k in ('A_to_B', 'useful_B', 'A_to_B_to_C', 'useful_C',
                                                'both', 'qualified')},
                economy=dict(minimum_synthesis=floor, fixed_at_cap=cap*fixed, payers=payers,
                             benchmark_at_cap=cap*terminal, cheapest=best),
                gates=checks, proceed=all(checks.values()))
