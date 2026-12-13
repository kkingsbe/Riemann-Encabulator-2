"""Build descendants at width six. The ranker sees no test table or test label."""
from ..ranking.proposals import BUDGET, SIZE, hit
from ..ranking.ranker import fit, selector
from ..routing.policy import VARIANTS, episodes, pairs, split
from ..scaling.policy import digest, key, require
from .checker import query
from .domain import candidates
from .model import learn, observations, ranker

CONTENT = ('structural', 'static', 'masked', 'severity')
ARMS = (*CONTENT, 'positional', 'combined', 'fixed', 'memory', 'random')
STRESS = ('structural', 'positional', 'combined')
IDENTITY = tuple(range(SIZE))


def play(panel, pair, arm, spec, permutation=IDENTITY):
    v, model = spec
    k = 6 if panel == 'main' else 7
    original = candidates(panel, pair, v)
    items = original if permutation is IDENTITY else tuple(original[i] for i in permutation)
    is_content = arm in CONTENT
    choose = ranker(model, k, pair, items) if is_content else selector(
        'adaptive' if arm == 'positional' else arm, model, k, pair)
    history, log, proof = [], [], 0
    for _ in range(BUDGET):
        j = choose(tuple(history))
        require(type(j) is int and 0 <= j < SIZE and all(i != j for i, _ in history),
                'invalid or repeated index')
        report, table = query(k, pair, items[j])
        history.append((j, report if is_content else report[0]))
        # Store the unpermuted recipe index for unambiguous trace comparison.
        log.append((permutation[j], report[0]))
        proof = proof or table
    return [log, proof]


def construct(arm, models, tune, guard, parent, pin=None):
    slate = []
    for j, model in enumerate(models):
        attempts = [play('main', p, arm, (j, model)) for p in tune]
        slate.append([sum(bool(w) for _, w in attempts),
                      sum(min(z for _, z in log) for log, _ in attempts), digest(attempts)])
    winner = min(range(VARIANTS), key=lambda v: (-slate[v][0], slate[v][1], v)) if pin is None else pin
    spec = [winner, models[winner]]
    records = [play('main', p, arm, spec) for p in guard]
    wins = sum(hit(x, records[i//4]) for i, x in enumerate(parent))
    baseline = sum(x[0] == 0 for x in parent)
    return dict(slate=slate, spec=spec, guard=[wins, baseline, digest(records)], accepted=wins > baseline)


def train(args):
    i, master = args
    seed = key(master, i)
    groups = split(key(seed, 'split'))
    development, tune, guard = (pairs(6, groups[stage]) for stage in ('fit', 'tune', 'guard'))
    original = episodes(6, guard, key(seed, 'guard'), 4)
    pooled = learn(groups['fit'])
    controls, census = [], []
    for v in range(VARIANTS):
        rows = [observations(p, v) for p in development]
        census.append(digest(rows))
        fits = fit(development, [[z[0] for z in row] for row in rows], key(seed, 'fit', v))
        controls.append({a: fits['adaptive' if a == 'positional' else a] for a in ARMS if a not in CONTENT})

    def rebuild(arm, pin=None):
        if arm in CONTENT:
            models = [pooled['static' if arm == 'masked' else arm]]*VARIANTS
        else:
            models = [m[arm] for m in controls]
        return construct(arm, models, tune, guard, original, pin)

    methods = {}
    for a in ARMS:
        pin = methods['structural']['spec'][0] if a == 'masked' else None
        methods[a] = rebuild(a, pin)
    restored = rebuild('structural')
    require(restored == methods['structural'], 'restored branch drift')
    return dict(i=i, groups=groups, census=census, guard=digest(original),
                controls=controls, methods=methods, restored=digest(restored))
