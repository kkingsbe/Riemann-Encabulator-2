"""Paired log cost by complete problem. All fixed competitors re-enter each draw."""
from math import exp, fsum, log

import numpy as np

from .domains import LEVELS
from .learn import FIXED
from ..library import require

BOOT = 12000


def geometric(cost):
    return exp(fsum(map(log,cost))/len(cost))


def saving(candidate, baseline):
    return round(1-candidate/baseline, 8)


def interval(rows, seed):
    rng = np.random.default_rng(int(seed, 16))
    n = len(rows)
    samples = []
    logs = np.log(rows)
    for _ in range(BOOT//100):
        ix = rng.integers(n, size=(100,n))
        means = logs[ix].mean(axis=1)
        samples.extend(1-np.exp(means[:,-1]-means[:,:-1].min(axis=1)))
    tail = .025/sum(map(len, LEVELS.values()))
    return np.quantile(samples, [tail,1-tail]).round(8).tolist()


def summarize(records, seed=None):
    cols = list(FIXED)
    learned = 'learned' in records[0]['claims']
    names = cols+(['learned'] if learned else [])
    counts = [r['claims'][cols[0]]['count'] for r in records]
    costs = {k:[r['claims'][k]['cost'] for r in records] for k in names}
    gm = {k:geometric(c) for k,c in costs.items()}
    totals = {k:sum(c) for k,c in costs.items()}
    leader = min(cols, key=gm.get)
    cheapest = min(cols,key=totals.get)
    matrix = np.array([costs[k] for k in names]).T
    switch = geometric(matrix[:,:len(cols)].min(axis=1))
    summary = dict(n=len(records), checked=len(records)*len(names), positive=sum(c>0 for c in counts),
                   solutions=sum(counts), control=leader, total_control=cheapest,
                   geometric={k:round(z,8) for k,z in gm.items()}, totals=totals,
                   switch=round(switch,8), room=saving(switch,gm[leader]))
    if learned:
        a, b = costs['learned'], costs[leader]
        def by_class(z):
            pairs = [(i,j) for i,j,c in zip(a,b,counts) if (c>0)==z]
            return (saving(geometric([i for i,j in pairs]),geometric([j for i,j in pairs]))
                    if pairs else None)
        summary.update(saving=saving(gm['learned'],gm[leader]),
                       total_saving=saving(totals['learned'],totals[cheapest]),
                       wins=sum(i<j for i,j in zip(a,b)), ties=sum(i==j for i,j in zip(a,b)),
                       losses=sum(i>j for i,j in zip(a,b)),
                       positive_saving=by_class(True), empty_saving=by_class(False))
        if seed:
            summary['interval'] = interval(matrix,seed)
    return summary


def verdict(groups, stage):
    require(set(groups) == set(LEVELS), 'missing field')
    checks, gains = {}, {}
    for domain, levels in groups.items():
        require(len(levels) == len(LEVELS[domain]), 'missing level')
        sizes = [r['geometric'][r['control']] for r in levels]
        checks[domain+'/rising'] = all(x < y for x,y in zip(sizes,sizes[1:]))
        checks[domain+'/room'] = all(r['room'] >= .04 for r in levels)
        checks[domain+'/varied'] = all(0 < r['positive'] < r['n'] for r in levels)
        if stage != 'screen':
            gain = 1-geometric([1-r['saving'] for r in levels])
            gains[domain] = round(gain,8)
            checks[domain+'/material'] = gain >= .03
            checks[domain+'/consistent'] = all(r['saving']>0 for r in levels)
            if stage == 'assessment':
                checks[domain+'/adjusted'] = all(r['interval'][0]>0 for r in levels)
    pooled = None
    if gains:
        pooled = round(1-geometric([1-g for g in gains.values()]),8)
        checks['useful'] = pooled >= .05
    return dict(groups=groups, gains=gains, combined=pooled, checks=checks, passed=all(checks.values()))
