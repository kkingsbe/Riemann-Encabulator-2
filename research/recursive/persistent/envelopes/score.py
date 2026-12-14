"""All primary comparisons are paired by entire theory, never by cell."""
from random import Random
from statistics import mean

from .engine import MODES
from ..library import require

FAMILIES = ('offsets', 'dilates')
FIXED = ('flat', 'basic', 'span', 'first', 'sorted', 'universal')
CUTS = [230_000, 560_000]


def bill(e, kind='total'):
    return e['cost'][kind]


def saved(x, y):
    return 1-x/y


def pair(row, result, kind):
    arms = row['arms']
    fresh = result['answers']
    require(row['seed'] == result['seed'], 'unpaired')
    out = {}
    for i, name in enumerate(('B', 'C')):
        # The cheapest complete recovery route wins on each theory separately.
        alternatives = row['cuts'][i]
        charges = [bill(alternatives['skip'][0], kind)] + [
            sum(bill(e, kind) for e in alternatives[mode][:2]) for mode in ('last', 'repair')]
        actual = bill(arms['full'][i+1], kind)
        competitor = min(bill(arms[m][i+1], kind) for m in FIXED)
        out[name] = [actual, min(charges), competitor]
    out['transfer'] = [bill(fresh['full'], kind), bill(fresh['B'], kind),
                       min(bill(fresh[m], kind) for m in FIXED)]
    return out


def interval(xs):
    # 99.2% two-sided paired percentile intervals, Bonferroni over six tests.
    rng = Random(20713)
    n = len(xs)
    means = sorted(sum(rng.choices(xs, k=n))/n for _ in range(10000))
    return [means[40], means[9959]]


def summarize(data, tested, confidence):
    pairs = list(zip(data, tested, strict=True))
    costs = {}
    for m in (*MODES, 'A', 'B'):
        last = [bill(r['answers'][m]) for r in tested]
        fit = [mean(bill(r['arms'][m][i]) for r in data) for i in range(3)] if m in MODES else []
        costs[m] = dict(train=fit, fresh=mean(last), end_to_end=sum(fit)+mean(last) if fit else None)
    scores = {}
    for kind in ('total', 'proposal', 'states'):
        groups = [pair(a, b, kind) for a, b in pairs]
        by_kind = {}
        for j, key in enumerate(('B', 'C', 'transfer')):
            rows = [p[key] for p in groups]
            for i, control in enumerate(('earlier' if j == 2 else 'withdraw', 'fixed'), 1):
                differences = [saved(r[0], r[i]) for r in rows]
                ci = interval(differences) if confidence and kind == 'total' else None
                doc = dict(mean_saving=mean(differences), interval=ci,
                           full=mean(r[0] for r in rows), control=mean(r[i] for r in rows),
                           wins=sum(x > 0 for x in differences), losses=sum(x < 0 for x in differences))
                if j < 2 and kind == 'total':
                    doc['at_cut'] = [sum(r[t] <= CUTS[j] for r in rows) for t in (0, i)]
                by_kind[key+'_'+control] = doc
        scores[kind] = by_kind
    return dict(n=len(data), costs=costs, comparisons=scores)


def summary(train, evaluation):
    all_runs = summarize(train, evaluation, True)
    families = {f: summarize([r for r in train if r['family'] == f],
                             [r for r in evaluation if r['family'] == f], False) for f in FAMILIES}
    aggregate = all_runs['comparisons']
    checks = dict(
        savings=all(x['mean_saving'] >= .05 and x['interval'][0] > 0
                    for x in aggregate['total'].values()),
        proposal=all(x['mean_saving'] > 0 for x in aggregate['proposal'].values()),
        coverage=all(aggregate['total'][k+'_withdraw']['at_cut'][0] -
                     aggregate['total'][k+'_withdraw']['at_cut'][1] >= .1*len(train) for k in 'BC'),
        replicated=all(x['mean_saving'] > 0 for f in families.values()
                       for x in f['comparisons']['total'].values()))
    return dict(passed=all(checks.values()), checks=checks, pooled=all_runs, families=families)
