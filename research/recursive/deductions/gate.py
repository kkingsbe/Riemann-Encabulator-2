"""Exhaustive opportunity and payback on public panels only."""
from collections import Counter, defaultdict
from math import comb
from ..integrals.fields import GROUPS, canonical, digest, require
from .algebra import ATOMS
from .language import enabled, extensions

LIMITS = dict(minimum=30, families=4, effect=5, draws=15, probability=5, horizon=100)


def better(rec, base):
    return (100*rec['work'] <= (100-LIMITS['effect'])*base['work']
            and rec['hits'] >= base['hits'])


def winner(scores, keys):
    return min(keys, key=lambda k: (scores[k]['work'], -scores[k]['hits'], k))


def statistics(cases, scores):
    work, counts = 0, [0, 0, 0]
    for row, cost in zip(cases, scores, strict=True):
        work += cost
        if row['positive']:
            size = row['states']['']['dim']**2
            for j, cap in enumerate((size, 2*size, 4*size)):
                counts[j] += cost <= cap
    return dict(work=work, hits=counts[1], budgets=counts)


def evaluate_group(group, entries, levels):
    n = int(group[-1])+1
    rows = [x['ledger'] for x in entries]
    base = {tag: statistics(rows, [row['full'][tag]['work'] for row in rows])
            for tag in rows[0]['full']}
    codes = [c for part in levels[:n] for c in part]
    bills = {c: [] for c in codes}
    effects = {c: bytearray() for c in codes}
    lower = []
    for row in rows:
        states = row['states']
        width = states['']['dim']
        # An effect is a sequence of actual derivations. Merely calling an
        # inactive rule does not produce a new method on this panel.
        ids = {}
        paths = {'': ('', row['setup'])}
        floor = min(x['work'] for x in row['full'].values())
        for code in codes:
            path, cost = paths[code[:-2]]
            node = states[path]
            if len(code) > 1:
                cost += 1
            if len(code) == 1 or enabled(code[-2], node['dim'], width):
                price, tape = node['steps'][code[-1]]
                cost += price
                if tape:
                    path += code[-1]
                    node = states[path]
            paths[code] = (path, cost)
            total = cost+node['finish']
            bills[code].append(total)
            floor = min(floor, total)
            effects[code].extend(ids.setdefault(node['effect'], len(ids)).to_bytes(2, 'big'))
        lower.append(floor)
    scores = {k: statistics(rows, v) for k, v in bills.items()}
    base.update({a: scores[a] for a in ATOMS})
    fixed = winner(base, base)
    greedy = winner(scores, ATOMS)
    for _ in range(n-1):
        nxt = winner(scores, extensions(greedy))
        if scores[nxt]['work'] >= scores[greedy]['work']:
            break
        greedy = nxt
    reference = min((base[fixed], scores[greedy]), key=lambda v: (v['work'], -v['hits']))
    best = winner(scores, codes)
    qualified = {k for k in codes if better(scores[k], reference)}
    families = Counter(x['case']['family'] for x in entries if x['ledger']['positive'])
    positives = sum(families.values())
    summary = dict(positive=positives, cases=len(rows), families=dict(families),
                   fixed=base, strongest=fixed, greedy=dict(program=greedy, **scores[greedy]),
                   benchmark=reference, minimum=dict(program=best, **scores[best]),
                   oracle=statistics(rows, lower), programs=len(scores), qualified=len(qualified),
                   reach=positives >= LIMITS['minimum'] and len(families) >= LIMITS['families'],
                   saturated=any(v['hits'] == positives for v in base.values()),
                   saving=1-scores[best]['work']/reference['work'])
    return summary, scores, {c: bytes(v) for c, v in effects.items()}, qualified


def discovery(levels, effects, qualified, stage):
    """Novelty is defined on the paired development and calibration panels."""
    names = ('dev1',) if stage == 1 else ('dev'+str(stage), 'check'+str(stage))
    def behavior(key):
        return b''.join(effects[name][key] for name in names)
    earlier = {behavior(c) for level in levels[:stage] for c in level}
    possible = {c for c in levels[stage] if behavior(c) not in earlier}
    good = possible.intersection(*(qualified[name] for name in names))
    distinct = len({behavior(c) for c in possible})
    useful = len({behavior(c) for c in good})
    draws = min(distinct, LIMITS['draws'])
    gain = comb(distinct-useful, draws)/comb(distinct, draws) if useful else 0.0
    return possible, good, dict(eligible=len(possible), new_behaviors=distinct,
                                useful_programs=len(good), useful_behaviors=useful,
                                maximum_gain_over_uniform=gain)


def registration(reg, code):
    return len(canonical(reg.records[reg.names[code]])) + (len(code)+1)//2


def training(entries, choices, reg):
    """Optimistic single-lineage cost with identical prefix and solve reuse."""
    bill = Counter(registration=sum(registration(reg, c) for c in choices))
    for entry in entries:
        row = entry['ledger']
        states = row['states']
        n = states['']['dim']
        bill['setup'] += row['setup']
        transitions, finals = set(), set()
        for code in choices:
            path = ''
            bill['scoring'] += 1
            for i in range(0, len(code), 2):
                if i:
                    bill['guards'] += 1
                    if not enabled(code[i-1], states[path]['dim'], n):
                        continue
                edge = path, code[i]
                price, tape = states[path]['steps'][code[i]]
                if edge not in transitions:
                    bill['reductions'] += price
                    transitions.add(edge)
                if tape:
                    path += code[i]
            if path not in finals:
                bill['terminal'] += states[path]['finish']
                finals.add(path)
    return bill


def diagnose(data, reg, levels):
    panels, scores, effects, good = {}, {}, {}, {}
    for g in GROUPS:
        panels[g], scores[g], effects[g], good[g] = evaluate_group(g, data['groups'][g], levels)
    possible, useful, links = {}, {}, {}
    for stage in (1, 2, 3):
        possible[stage], useful[stage], links[str(stage)] = discovery(levels, effects, good, stage)
    counts = Counter()
    price_a = training(data['groups']['dev1'], levels[1], reg)
    cap = LIMITS['horizon']
    reference = panels['check3']['benchmark']['work']
    fixed = panels['check3']['fixed'][panels['check3']['strongest']]['work']
    cheapest = None
    floor = None
    for a in sorted(possible[1]):
        counts['A'] += 1
        choices = extensions(a)
        price_b = training(data['groups']['dev2'], choices, reg)
        for b in choices:
            if b not in possible[2]:
                continue
            counts['AB'] += 1
            counts['useful_B'] += b in useful[2]
            final = extensions(b)
            price_c = training(data['groups']['dev3'], final, reg)
            ledger = price_a+price_b+price_c
            overhead = sum(ledger.values())
            for c in final:
                if c not in possible[3]:
                    continue
                counts['ABC'] += 1
                both = b in useful[2] and c in useful[3]
                counts['both'] += both
                counts['useful_C'] += c in useful[3]
                load = sum(registration(reg, key) for key in (a, b, c))
                floor = overhead+load if floor is None else min(floor, overhead+load)
                execution = scores['check3'][c]['work']
                saving = reference-execution
                paid = 2*(overhead+load) <= cap*saving
                counts['payers'] += paid
                counts['joint'] += both and paid
                total = overhead+load+cap*execution
                if cheapest is None or total < cheapest['total']:
                    cheapest = dict(programs=[a, b, c], cost=dict(ledger), train=overhead,
                                    load=load, execution=execution, total=total,
                                    break_even=(overhead+load)/saving if saving > 0 else None)
    checks = dict(reach=all(v['reach'] for v in panels.values()),
                  unsaturated=all(not panels[g]['saturated'] for g in GROUPS[1:]),
                  opportunity=all(good[g] for g in GROUPS[1:]),
                  discovery=all(100*links[s]['maximum_gain_over_uniform'] >= LIMITS['probability']
                                for s in ('2', '3')),
                  linked=counts['both'] > 0, payback=counts['payers'] > 0,
                  same_lineage=counts['joint'] > 0)
    return dict(panels=panels, limits=LIMITS, links=links, scores=digest(scores),
                chains={k: counts[k] for k in ('A', 'AB', 'ABC', 'useful_B', 'useful_C', 'both',
                                               'payers', 'joint')},
                economy=dict(minimum_startup=floor, benchmark_at_cap=cap*reference,
                             fixed_at_cap=cap*fixed, cheapest=cheapest),
                gates=checks, proceed=all(checks.values()))
