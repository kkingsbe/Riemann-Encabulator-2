"""Exact opportunity at arbitrary tree depth, computed on public cases only."""
from functools import lru_cache
from itertools import permutations
from ..persistent.library import require
from ..persistent.search import rank, score
from .domain import SPEC


def route(tree, flags):
    depth = 0
    while type(tree) is list:
        rule, left, right = tree
        tree = left if flags[rule] else right
        depth += 1
    return tree, depth


def measure_tree(tree, rows):
    return score(rows, [route(tree, row['features']) for row in rows])


def best_split(rows):
    choices = list(SPEC['atoms'])
    choices.extend([test, a, b] for test in SPEC['tests']
                   for a, b in permutations(SPEC['atoms'], 2))
    return min(choices, key=lambda t: rank(measure_tree(t, rows)))


def optimum(rows):
    """Minimum work ignoring the hit constraint. A nonconstant split shrinks both sides."""
    @lru_cache(None)
    def best(ids):
        candidates = [(sum(rows[i]['costs'][name] for i in ids), name)
                      for name in SPEC['atoms']]
        for test in SPEC['tests']:
            yes = tuple(i for i in ids if rows[i]['features'][test])
            if not yes or len(yes) == len(ids):
                continue
            no = tuple(i for i in ids if not rows[i]['features'][test])
            y, a = best(yes)
            n, b = best(no)
            candidates.append((len(ids)+y+n, [test, a, b]))
        return min(candidates, key=lambda item: item[0])
    work, tree = best(tuple(range(len(rows))))
    if type(tree) is list:
        work += sum(r['inspect'] for r in rows)
    atom = min(SPEC['atoms'], key=lambda k: sum(r['costs'][k] for r in rows))
    bare = sum(r['costs'][atom] for r in rows)
    if bare <= work:
        tree, work = atom, bare
    require(measure_tree(tree, rows)['work'] == work, 'tree cost')
    return dict(work=work, tree=tree, states=best.cache_info().currsize)


def analyze(rows):
    fixed = {k: measure_tree(k, rows) for k in SPEC['atoms']}
    name = min(fixed, key=lambda k: rank(fixed[k]))
    split = best_split(rows)
    base = measure_tree(split, rows)
    floor = optimum(rows)
    positive = sum(r['positive'] for r in rows)
    gain = base['work']-floor['work']
    require(gain >= 0, 'inverted bound')
    return dict(cases=len(rows), positives=positive, residuals=sum(r['residual']['rows'] > 0 for r in rows),
                fixed=fixed, cheapest=name, split=split, reference=base, optimum=floor,
                perfect=sum(min(r['costs'].values()) for r in rows), saving=gain,
                unsaturated=all(v['solves'] < positive for v in (*fixed.values(), base)),
                opportunity=100*gain >= 5*base['work'])


def gate(panels, sample_costs):
    # Only stages two and three are required for a later controlled three-round run.
    later = [panels[i] for i in (2, 3, 4, 5)]
    budget = 50*panels[5]['saving']
    costs = sum(sample_costs[:3])
    checks = dict(reach=all(p['positives'] >= 30 for p in panels[:6]),
                  residuals=all(p['residuals'] >= 10 for p in panels[:6]),
                  unsaturated=all(p['unsaturated'] for p in later),
                  opportunity=all(p['opportunity'] for p in later),
                  affordable=costs <= budget)
    return dict(checks=checks, maximum_startup=budget, minimum_search=costs,
                eligible=all(checks.values()))
