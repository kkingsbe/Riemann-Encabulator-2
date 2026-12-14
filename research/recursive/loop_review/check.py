"""Read the existing pilot without rerunning it or opening assessment labels."""
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path

from ..conjectures.domain import REPS, leaves, read
from ..conjectures.run import evidence
from ..scaling.policy import digest, require

ROOT = Path(__file__).resolve().parents[1]


def sources(shape):
    """Propagate literal rules, then project the endpoints onto symmetry classes."""
    edges = defaultdict(set)
    for k, _, r, t in leaves():
        edges[k, r].add(t)
    paths = {(r, t) for (k, r), targets in edges.items() if k == shape[0] for t in targets}
    for k in shape[1:]:
        paths = {(r, t) for r, s in paths for t in edges.get((k, s), ())}
    return {REPS[r] for r, t in paths if REPS[r] != REPS[t]}


def pilot_rows(n):
    if n != 4:
        return evidence(ROOT/f'loop/results/pilot{n}.json.gz')
    stored = evidence(ROOT/'operations/results/development.json.gz')
    require(digest(stored) == read(ROOT/'operations/results/fit.json')['development'],
            'changed development evidence')
    return [[ids, code, 13, [facts[x] for x in ('AB', 'BC', 'CD', 'ABC', 'BCD')]]
            for ids, code, _, facts in stored['rows']]


def bitmap(flags):
    return int(''.join('1' if flag else '0' for flag in flags), 2)


def optimum(rows, n, laws, panel):
    """Exact subset DP for the pilot only, independent of the branch-and-bound search."""
    names = 'ABCDE'[:n]
    parts = [names[i:i+m] for m in range(2, n) for i in range(n-m+1)]
    # The pilot tie rule picks the even split between leaves. Four-leaf spans
    # have a unique middle split. The five-leaf root splits into AB and CDE.
    splits = {'ABC': ('AB', 'C'), 'BCD': ('B', 'CD'), 'CDE': ('CD', 'E'),
              'ABCD': ('AB', 'CD'), 'BCDE': ('BC', 'DE'), 'ABCDE': ('AB', 'CDE')}

    def builds(part):
        if len(part) == 1:
            return frozenset()
        if len(part) == 2:
            return frozenset([part])
        left, right = splits[part]
        return builds(left) | builds(right) | {part}

    width = 3*n+1
    require(all(k == width and len(path) == n and len(facts) == len(parts) and
                all(item[0] == (2 << (3*len(p))) for p, item in zip(parts, facts))
                for path, _, k, facts in rows), 'expected pilot widths')
    size = {s: 2 << (3*len(s)) for s in parts}
    needed = builds(names) - {names}
    good = bitmap(row[1] == 0 for row in rows)
    slow = bitmap(row[1] != 1 for row in rows)
    choices, costs = {}, {}
    features = 0
    for j, s in enumerate(parts):
        suffix = s.endswith(names[-1])
        masks = laws['suffix' if suffix else 'prefix']['proven']
        flags = [row[3][j] for row in rows]
        checks = [(size[s], bitmap(not f[1] for f in flags))]
        if suffix:
            checks.append((4*size[s], bitmap(not f[2] for f in flags)))
        checks.append((8*size[s]+len(masks), bitmap(any(not f[3] & m for m in masks)
                                                    for f in flags)))
        features += 1+int(suffix)+len(masks)
        for kind, (cost, rejected) in zip('ETW' if suffix else 'EW', checks):
            require(not rejected & good, 'positive path rejected')
            costs[s+'/'+kind] = (builds(s), rejected, cost)
            if rejected:
                key = s, rejected
                choices[key] = min(cost, choices.get(key, cost))
    # A second test with the same rejection set on the same table cannot help.
    options = [(builds(s), rejected, cost) for (s, rejected), cost in choices.items()]

    def price(order):
        live, paid, built = (1 << len(rows))-1, 0, set()
        for token in order:
            parts_used, rejected, cost = costs[token]
            paid += live.bit_count()*(cost+sum(size[p] for p in parts_used-built))
            live &= ~rejected
            built.update(parts_used)
        return (paid+live.bit_count()*((2 << width)+sum(size[p] for p in needed-built))
                +(live & slow).bit_count()*(8 << width))

    order = []
    while len(order) < len(costs):
        best, where, token = min((price(order[:j]+[t]+order[j:]), j, t)
                                 for j in range(len(order)+1) for t in costs if t not in order)
        if best >= price(order):
            break
        order.insert(where, token)
    require(price(order) == panel['greedy']['work'] == price(panel['greedy']['order']),
            'greedy result mismatch')
    nested = [s+'/'+kind for s in parts for kind in ('ET' if s.endswith(names[-1]) else 'E')]
    require(price(nested) == panel['fixed']['nested'], 'nested cost mismatch')

    @lru_cache(None)
    def visit(mask):
        # The set of previously executed tests determines the live rows and
        # materialized tables on every survivor, irrespective of their order.
        live = (1 << len(rows))-1
        built = set()
        for i, (parts_used, rejected, _) in enumerate(options):
            if mask >> i & 1:
                live &= ~rejected
                built.update(parts_used)
        count = live.bit_count()
        best = count*((2 << width)+sum(size[p] for p in needed-built))
        best += (live & slow).bit_count()*(8 << width)
        for i, (parts_used, rejected, cost) in enumerate(options):
            if live & rejected:
                bill = count*(cost+sum(size[p] for p in parts_used-built))
                best = min(best, bill+visit(mask | (1 << i)))
        return best

    training = len(rows)*(14*sum(size.values())+features+(2 << width))
    training += slow.bit_count()*(8 << width)
    return visit(0), training


def check():
    pilot = read(ROOT/'loop/results/pilot.json')
    laws = read(ROOT/'conjectures/results/fit.json')['laws']
    report = {}
    total = 0
    for n in (3, 4, 5):
        rows = pilot_rows(n)
        panel = pilot['panels'][str(n)]
        require(digest(rows) == panel['digest'], 'pilot evidence drift')
        minimum, charge = optimum(rows, n, laws, panel)
        require(panel['optimum']['exhaustive'] and minimum == panel['optimum']['work'],
                'optimal work mismatch')
        require(charge == panel['evidence'], 'evidence bill mismatch')
        total += charge
        report[n] = dict(minimum=minimum, evidence=charge,
                         greedy=panel['greedy']['work'], nested=panel['fixed']['nested'])
    left, right = sources((4,)*4), sources((4,)*5)
    limits = pilot['decision']['limits']
    cap = limits['sweeps']
    baseline = report[5]['nested']
    return dict(pilot=digest(pilot), orders=report, four=sorted(left), five=sorted(right),
                union=sorted(left | right), needed=4*limits['families'],
                synthesis=total, fixed_at_cap=cap*baseline,
                sweeps_if_execution_free=total/baseline,
                sweeps_if_best_static=total/(baseline-report[5]['minimum']))


if __name__ == '__main__':
    print(json.dumps(check(), indent=2))
