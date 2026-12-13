"""Choose an order on fit examples, then tune the menu and validate separately."""
from ..routing.policy import VARIANTS, episodes, pairs, split
from ..scaling.policy import digest, key, require
from .proposals import evaluate, hit, label
from .ranker import fit, selector

ARMS = ('adaptive', 'fixed', 'masked', 'shuffled', 'combined', 'memory', 'frequency', 'random')


def run_tool(k, p, arm, spec, aligned=False):
    v, model = spec
    return evaluate(k, p, v, selector(arm, model, k, p), aligned)


def construct(arm, models, tune, guard, parent, pin=None):
    # Every menu is tuned afresh after the intervention. Masking is a separate
    # diagnostic which uses the adaptive winner's menu without retuning.
    slate = []
    for j, model in enumerate(models):
        attempts = [run_tool(6, p, arm, (j, model)) for p in tune]
        slate.append([sum(bool(w) for _, w in attempts),
                      sum(min(z for _, z in log) for log, _ in attempts), digest(attempts)])
    winner = min(range(VARIANTS), key=lambda v: (-slate[v][0], slate[v][1], v)) if pin is None else pin
    spec = [winner, models[winner]]
    records = [run_tool(6, p, arm, spec) for p in guard]
    wins = sum(hit(x, records[i//4]) for i, x in enumerate(parent))
    baseline = sum(x[0] == 0 for x in parent)
    return dict(slate=slate, spec=spec, guard=[wins, baseline, digest(records)], accepted=wins > baseline)


def train(args):
    i, master = args
    seed = key(master, i)
    groups = split(key(seed, 'split'))
    development, tune, guard = (pairs(6, groups[stage]) for stage in ('fit', 'tune', 'guard'))
    original = episodes(6, guard, key(seed, 'guard'), 4)
    builders, census = [], []
    for v in range(VARIANTS):
        rows = [label(p, v) for p in development]
        census.append(digest(rows))
        builders.append(fit(development, rows, key(seed, 'fit', v)))

    def rebuild(arm, pin=None):
        models = [m['fixed' if arm == 'masked' else arm] for m in builders]
        return construct(arm, models, tune, guard, original, pin)

    methods = {}
    for a in ARMS:
        pin = methods['adaptive']['spec'][0] if a == 'masked' else None
        methods[a] = rebuild(a, pin)
    # Return to the pre-construction checkpoint after replacing the feedback
    # ranking by its optimal open-loop triple. Restore and reconstruct again.
    restored = rebuild('adaptive')
    require(restored == methods['adaptive'], 'restored branch drift')
    require(methods['masked']['spec'][1][0] == methods['adaptive']['spec'][1][0], 'first attempt')
    return dict(i=i, groups=groups, census=census, guard=digest(original),
                models=builders, methods=methods, restored=digest(restored))
