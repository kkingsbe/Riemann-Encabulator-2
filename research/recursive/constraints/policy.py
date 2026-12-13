"""One common construction checkpoint and matched downstream searches."""
from functools import lru_cache
from random import Random

import numpy as np

from ..codes.truth import REPS
from ..ranking.ranker import masks, order
from ..routing.catalogue import joins
from ..scaling.policy import digest, key, require
from ..structural.features import canonical, layout
from ..structural.model import solve
from .domain import RESERVE, WIDTH, check, menu, panels, statements
from .synthesis import HAND, LITERALS, induce, predictions

ARMS = ('learned', 'static', 'hand', 'combined', 'fixed', 'random_rule', 'union', 'masked')
VARIANTS = range(8)


@lru_cache(None)
def strata():
    eligible = {REPS[r] for r, _ in panels()['held']}
    families = {REPS[r] for r, _ in statements('wide')}-set(RESERVE)
    density = {f: sum(len(joins(7, r, t)) for r, t in statements('wide') if REPS[r] == f)
               for f in eligible}
    active = sorted(eligible, key=lambda f: (-density[f], f))
    return active[:6], active[6:], sorted(families-eligible)


def split(seed):
    rng = Random(seed)
    groups = {s: [] for s in ('fit', 'tune', 'guard', 'held')}
    for original, sizes in zip(strata(), [(3, 1, 1, 1), (4, 1, 1, 3), (10, 3, 3, 4)], strict=True):
        pool = original.copy()
        rng.shuffle(pool)
        require(len(pool) == sum(sizes), 'population drift')
        for name, n in zip(groups, sizes, strict=True):
            groups[name].extend(pool[:n])
            del pool[:n]
    return groups


def problems(panel, families):
    return [p for p in statements(panel) if REPS[p[0]] in families]


@lru_cache(6000)
def setup(panel, pair, variant, tape=0):
    items = menu(panel, pair, variant, tape)
    require(len(set(items)) == 25, 'invalid list')
    seq = canonical(items)
    indices = tuple(items.index(item) for item in seq)
    x = layout(WIDTH[panel], pair, seq)[0]
    # Precompile against single premises. No prospective long table is read.
    reject = [0]*len(LITERALS)
    for j, item in enumerate(items):
        if len(item) == 2:
            for n, reason in enumerate(predictions(*item)):
                if reason:
                    reject[n] |= 1 << j
    return indices, x, tuple(reject)


@lru_cache(40)
def census(family):
    gram = None
    logs = [[] for _ in VARIANTS]
    for panel in ('main', 'wide'):
        k = WIDTH[panel]
        for pair in problems(panel, [family]):
            for v in VARIANTS:
                indices, x, _ = setup(panel, pair, v)
                row = [check(k, pair, z)[0] for z in menu(panel, pair, v)]
                logs[v].append(row)
                data = np.column_stack((x, [int(row[j] == 0) for j in indices])).astype(float)
                if gram is None:
                    gram = np.zeros((data.shape[1], data.shape[1]))
                gram += data.T @ data
    return gram, logs, digest(logs)


def fit(families):
    parts = [census(f) for f in families]
    gram = sum(part[0] for part in parts)
    fixed = [order(masks([row for _, logs, _ in parts for row in logs[v]])) for v in VARIANTS]
    return dict(weights=solve(gram, len(gram)-1), fixed=fixed, census=[p[2] for p in parts],
                menus=int(gram[0, 0]//64//25), induction=induce(families))


def priorities(panel, pair, v, weights, tape):
    indices, x, _ = setup(panel, pair, v, tape)
    values = x @ weights
    return tuple(indices[j] for j in (-values).argsort(kind='stable'))


def select(ordering, reject, program):
    blocked = 0
    for n in program:
        blocked |= reject[n]
    # Defer, then pad if necessary. Never manufacture extra evaluation slots.
    return sorted(ordering, key=lambda j: (blocked >> j) & 1)[:3]


def play(panel, pair, spec, weights, priorities_by_menu, tape=0):
    v, program, fixed = spec
    items = menu(panel, pair, v, tape)
    if v not in priorities_by_menu:
        priorities_by_menu[v] = priorities(panel, pair, v, weights, tape)
    ordering = fixed or priorities_by_menu[v]
    chosen = select(ordering, setup(panel, pair, v, tape)[2], program)
    require(len(set(chosen)) == 3, 'budget')
    log, proof = [], 0
    for j in chosen:
        value, table = check(WIDTH[panel], pair, items[j])
        log.append((j, value))
        proof = proof or table
    return [log, proof]


def evaluate(pairs, spec, weights, cache):
    records = [play('wide', p, spec, weights, cache[p]) for p in pairs]
    return [sum(bool(f) for log, f in records), sum(min(v for _, v in log) for log, f in records),
            digest(records)]


def train(args):
    i, master = args
    seed = key(master, i)
    groups = split(key(seed, 'split'))
    model = fit(groups['fit'])
    weights = np.asarray(model['weights'], dtype=np.int64)
    learned = model['induction']['program']
    programs = dict(learned=learned, hand=list(HAND), union=list(range(len(LITERALS))),
                    random_rule=sorted(Random(key(seed, 'random')).sample(range(len(LITERALS)), len(learned))))
    tune, guard = (problems('wide', groups[s]) for s in ('tune', 'guard'))
    cache = {p: {} for p in tune+guard}

    def build(arm, reference=None):
        specs = [[v, programs.get(arm, []), model['fixed'][v] if arm == 'fixed' else
                  [0, 1, 2] if arm == 'combined' else []] for v in VARIANTS]
        slate = [evaluate(tune, spec, weights, cache) for spec in specs]
        winner = min(VARIANTS, key=lambda v: (-slate[v][0], slate[v][1], v))
        spec = specs[winner]
        validation = evaluate(guard, spec, weights, cache)
        accepted = reference is None or validation[0] >= reference['guard'][0]
        return dict(slate=slate, winner=winner, guard=validation, accepted=accepted,
                    spec=spec if accepted else reference['spec'])

    baseline = build('static')
    treatment = build('learned', baseline)
    # Remove the learned predicate *before* tuning. Restore at the same point.
    removed = build('static')
    restored = build('learned', removed)
    require(removed == baseline and restored == treatment, 'intervention drift')
    methods = dict(learned=treatment, static=removed)
    for a in ('hand', 'combined', 'fixed', 'random_rule', 'union'):
        methods[a] = build(a, removed if a in programs else None)
    methods['masked'] = dict(spec=[treatment['spec'][0], [], []])
    return dict(i=i, groups=groups, model=model, programs=programs, methods=methods,
                restored=digest(restored), removed=digest(removed))
