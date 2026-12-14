"""Evolve one branching method on checked graph proofs. No target data."""
from math import fsum, log

import numpy as np

from .native import DIM
from ..library import require, digest

ROUNDS, CHILDREN, ELITES = 12, 40, 8
SCALE = [80,2,2,.3,1,3,4,1,1,.4,.5,4,.5,.4,.75,1,.5,1,2,8,8]


def score(*pairs):
    a = [0]*DIM
    for i, w in pairs:
        a[i] = w
    return a


def small(i):
    return score((0,-100000), (i,1))


FIXED = {
    'degree': small(1), 'active': small(2), 'impact': small(4),
    'degree_minus_width': score((1,1), (0,-1)),
    'active_ratio': score((10,1)), 'impact_ratio': score((11,1)),
    'degree_ratio': score((12,1)), 'impact_only': score((4,1)),
    'tradeoff': score((4,1), (0,-60)), 'tight': small(5),
    'force': score((0,-100000), (5,1), (6,1)),
    'pressure': small(15), 'weakest': small(16),
    'chain_ratio': score((17,1)), 'tight_ratio': score((19,1)),
}


def method(weights):
    body = dict(type='prefix-split-v1', weights=weights)
    return dict(id=digest(body), body=body)


def deploy(record):
    w = record['body']['weights']
    require(record == method(w), 'method identity')
    return w


def propose(elite, rng, generation):
    pop = np.array(elite)
    parents = rng.integers(len(pop), size=CHILDREN)
    initial = pop[parents]
    direction = initial / np.max(abs(initial)/SCALE, axis=1)[:,None]
    noise = rng.normal(0, .5/(1+generation/5), initial.shape)*SCALE
    children = np.rint((direction+noise)*100).astype(np.int64).tolist()
    return parents.tolist(), elite+children


def learn(source, experiment, key):
    """The callback accepts weights and returns independently checked costs."""
    rng = np.random.default_rng(int(key,16))
    elite = list(FIXED.values())
    for t in range(ROUNDS):
        parents, population = propose(elite, rng, t)
        costs = experiment(population)
        require(len(costs) == len(population) and all(len(c)==source for c in costs),
                'missing source evidence')
        # Round before sorting so libm differences do not break near ties.
        losses = [round(fsum(map(log, c))/source, 10) for c in costs]
        keep = sorted(range(len(population)), key=losses.__getitem__)[:ELITES]
        elite = [population[j] for j in keep]
        yield dict(generation=t, parents=parents, weights=population, losses=losses,
                   retained=keep, winner=method(elite[0]))
