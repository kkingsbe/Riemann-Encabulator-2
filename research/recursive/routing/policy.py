"""Fit one interpretable routing rule, then build a ranked constructor."""
from functools import lru_cache
from random import Random

from ..codes.truth import REPS, verify
from ..scaling.bank import banks
from ..scaling.native import evaluate
from ..scaling.policy import EXPERT, digest, key, require
from .catalogue import SHAPES, index, joins, lemmas, read_bank
from .native import expert, trial

ARMS = ('learned', 'blocked', 'frozen', 'random', 'nearest', 'memory',
        'gate', 'compose', 'match', 'combined', 'flexible', 'constant')
ALLOCATIONS = ('gate', 'one', 'five', 'combined')
LIMIT = {'one': 1, 'five': 5, 'combined': 25}
VARIANTS = 8
# A choice never sees scored proposals, reachability, family ID or task labels.
NAMES = ('joins', 'exact five', 'source five', 'target five', 'intermediates',
         'source ones', 'target ones', 'distance', 'prefixes', 'suffixes')
STUMPS = tuple((j, cut) for j in range(len(NAMES)) for cut in (1, 2, 4, 8, 16))


@lru_cache(None)
def bank():
    return read_bank()


def split(seed):
    # Two strata ensure some of Study 8's previously unreachable problems in
    # every phase. No family identifier is an input to the learned selector.
    rng = Random(seed)
    old = [10, 24, 42, 46, 76, 138]
    rest = sorted({REPS[r] for r, _ in bank()[6]}-set(old))
    rng.shuffle(old)
    rng.shuffle(rest)
    return dict(fit=old[:2]+rest[:14], tune=old[2:3]+rest[14:18],
                guard=old[3:4]+rest[18:22], held=old[4:]+rest[22:])


def pairs(k, families):
    return [(r, s) for r, s in bank()[k] if REPS[r] in families]


@lru_cache(None)
def features(k, r, t):
    src, dst, parents = index()
    links, laws = joins(k, r, t), lemmas()
    return (len(links), sum((r, t) in v for v in parents.values()),
            sum(laws[i][0] == 5 for i in src.get(r, ())),
            sum(laws[j][0] == 5 for j in dst.get(t, ())),
            len({laws[i][3] for i, j in links}), r.bit_count(), t.bit_count(),
            (r ^ t).bit_count(), len(src.get(r, ())), len(dst.get(t, ())))


def decide(rule, x):
    j, cut, left, right = rule
    return left if j < 0 or x[j] < cut else right


@lru_cache(None)
def ordered(r, t, mode):
    def priority(item):
        f, laws = item
        # Prefer an exact shorter identity, then source or target support.
        tier = (0 if (r, t) in laws else 1 if any(a == r for a, _ in laws)
                else 2 if any(b == t for _, b in laws) else 3)
        return (tier, (-len(laws), len(laws), f.bit_count(), -f.bit_count())[mode], f)
    return tuple(f for f, _ in sorted(index()[2].items(), key=priority))


@lru_cache(None)
def gate_plan(k, r, t, variant, memory=0):
    fs = (memory,) if memory else ordered(r, t, variant % 4)
    grid = [(j, g) for j in range(5) for g in SHAPES[k]]
    if k == 7:
        # Interleave slots so that even a 25-call sample can visit all five.
        grid = [(j, g) for g in SHAPES[k] for j in range(5)]
        Random(key('shape', variant)).shuffle(grid)
    stride = 1 if variant < 4 or memory else 5
    return tuple((fs[i % stride], *grid[i//stride]) for i in range(25))


@lru_cache(None)
def plan(k, r, t, action, variant, memory=0):
    """A dedicated tool or the strong hand-written two-method allocation."""
    if action == 'memory':
        return gate_plan(k, r, t, 0, memory) if memory else ()
    if action == 'gate':
        return gate_plan(k, r, t, variant)
    links = list(joins(k, r, t))
    if variant:
        Random(key('order', variant)).shuffle(links)
    if action in LIMIT:
        return tuple((links[:LIMIT[action]] + list(gate_plan(k, r, t, variant)))[:25])
    require(action == 'compose', 'unknown action')
    return tuple(links[j % len(links)] for j in range(25)) if links else ()


def attempt(k, r, t, action, variant, memory=0):
    proposals = plan(k, r, t, action, variant, memory)
    return trial(k, r, t, proposals) if proposals else (0, 0, 999)


def fit_rule(examples, actions, candidates):
    """Learn allocation on each side of a threshold, with a constant on ties."""
    def leaf(rows):
        counts = [sum(y[a] for x, y in rows) for a in actions]
        return max(counts), actions[counts.index(max(counts))]
    score, action = leaf(examples)
    rule = (-1, 0, action, action)
    for j, cut in candidates:
        low = [row for row in examples if row[0][j] < cut]
        high = [row for row in examples if row[0][j] >= cut]
        if not low or not high:
            continue
        v, left = leaf(low)
        w, right = leaf(high)
        if v+w > score:
            score = v+w
            rule = (j, cut, left, right)
    return rule


def learn(families, seed):
    problems = pairs(6, families)
    log, examples, early = [], [], []
    for r, t in problems:
        results = {a: attempt(6, r, t, a, 0) for a in (*ALLOCATIONS, 'compose')}
        item = features(6, r, t), {a: int(bool(z[0])) for a, z in results.items()}
        examples.append(item)
        log.append([r, t, results])
        if REPS[r] in families[:1]+families[2:9]:
            early.append(item)
    deck = list(STUMPS)
    rng = Random(seed)
    rng.shuffle(deck)
    exclusive = ('gate', 'compose')
    random_rule = (*deck[0], *rng.sample(exclusive, 2))
    models = dict(learned=fit_rule(examples, exclusive, deck),
                  blocked=fit_rule(examples, exclusive, []),
                  frozen=fit_rule(early, exclusive, deck), random=random_rule,
                  nearest=[(x, next(a for a in exclusive if y[a])) for x, y in examples
                           if len({y[a] for a in exclusive}) == 2],
                  gate=None, compose=None, combined=None, match=(0, 1, 'gate', 'compose'),
                  flexible=fit_rule(examples, ALLOCATIONS, deck),
                  constant=fit_rule(examples, ALLOCATIONS, []))
    return models, log


def action_for(arm, model, k, r, t):
    if arm in ('gate', 'compose', 'combined', 'memory'):
        return arm
    x = features(k, r, t)
    if arm == 'nearest':
        def distance(item):
            return sum(abs(a-b) for a, b in zip(item[0], x))
        return min(model, key=distance)[1] if model else 'gate'
    return decide(model, x)


def direct(families, seed):
    # Same search-with-memory comparator as Study 8. Keep the most frequently
    # rediscovered distinct tables for a common eight-way tuning budget.
    five = banks()[1][5]
    available = sorted(set(families) & set(five))
    rng = Random(seed)
    rows = [(5, *rng.choice(five[rng.choice(available)]), rng.getrandbits(64), 256)
            for _ in range(160)]
    outcomes = evaluate([EXPERT], rows)[0].tolist()
    winners = {}
    for (_, r, t, _, _), (cost, word, first) in zip(rows, outcomes):
        if not cost:
            verify(5, 2*word, r, t)
            winners[2*word] = winners.get(2*word, 0)+1
    top = sorted(winners, key=lambda f: -winners[f])[:VARIANTS]
    return (top+[0]*VARIANTS)[:VARIANTS], outcomes


def episodes(k, problems, seed, repeats):
    rng = Random(seed)
    tasks = [(r, t, rng.getrandbits(64)) for r, t in problems for _ in range(repeats)]
    return expert(k, tasks)


def route(arm, model, variant, k, r, t):
    action = action_for(arm, model, k, r, t)
    m = model[variant] if arm == 'memory' else 0
    return action, attempt(k, r, t, action, variant, m)


def tail_win(parent, tail):
    # Exact successes during the first 487 attempts are unchanged. An empty
    # recipe leaves all original attempts available.
    return bool(parent[2] and parent[2] <= 487) or bool(tail[0]) or (
        tail[2] == 999 and parent[0] == 0)


def construct(arm, model, tune, guard, original):
    slates = []
    for variant in range(VARIANTS):
        log = [route(arm, model, variant, 6, r, t) for r, t in tune]
        slates.append([sum(bool(z[0]) for _, z in log), sum(z[2] for _, z in log), digest(log)])
    best = min(range(VARIANTS), key=lambda j: (-slates[j][0], slates[j][1]))
    history = [route(arm, model, best, 6, r, t) for r, t in guard]
    wins = sum(tail_win(p, z) for (_, z), group in zip(history, original) for p in group)
    baseline = sum(p[0] == 0 for group in original for p in group)
    return dict(model=model, slate=slates, variant=best, accepted=wins > baseline,
                guard=[wins, baseline, digest(history)])


def train(args):
    i, master = args
    seed = key(master, i)
    groups = split(key(seed, 'split'))
    models, observations = learn(groups['fit'], key(seed, 'learn'))
    models['memory'], searches = direct(groups['fit'], key(seed, 'memory'))
    tune, guard = (pairs(6, groups[x]) for x in ('tune', 'guard'))
    raw = episodes(6, guard, key(seed, 'guard'), 4)
    args = tune, guard, [raw[j:j+4] for j in range(0, len(raw), 4)]
    # Replay from before the rule first determines which descendant to build.
    methods = {a: construct(a, models[a], *args) for a in ARMS}
    restored = {}
    for a in ('learned', 'flexible'):
        again = construct(a, models[a], *args)
        require(again == methods[a], 'restore drift')
        restored[a] = digest(again)
    return dict(i=i, groups=groups, observations=observations, memory=searches,
                guard=digest(raw), methods=methods, restored=restored)
