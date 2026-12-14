"""Report family discovery, width expansion and matched budgets separately."""
from collections import Counter, defaultdict
from random import Random

from ..conjectures.domain import leaves, REPS
from ..scaling.policy import digest, require
from .compiler import FIXED
from .domain import PANELS, rules
from .reach import TARGETS, history

ARMS = ['compiled', 'removed', 'restored', 'empirical', *FIXED]
ROUNDS = 128


def relations(paths):
    rows = set()
    for path in paths:
        r, *_, t = rules(path)
        rows.add((REPS[r], REPS[t], sum(leaves()[i][0] for i in path)-3))
    return rows


def compare(name, paths, runs, fit, seed):
    k = sum(PANELS[name][0])-3
    groups = defaultdict(list)
    for i, path in enumerate(paths):
        r, *_, t = rules(path)
        groups[r, t].append(i)
    require(runs['compiled'] == runs['restored'], 'restoration changed')
    require(runs['removed'] == runs[fit['fallback']], 'removal failed')
    oracle = runs['direct']
    base, prior = history()
    arms = {}
    for arm in ARMS:
        trace = runs[arm]
        require(len(trace) == len(paths), 'length')
        ok = [i for i, (_, _, h) in enumerate(trace) if h]
        require(all(trace[i][2] == oracle[i][2] for i in ok), 'false solution')
        missed = sum(bool(z[2]) for z in oracle)-len(ok)
        require(arm == 'empirical' or missed == 0, 'unsafe certified rejection')
        fam = {(r, t) for r, t, _ in relations(paths[i] for i in ok)}
        arms[arm] = dict(work=sum(x[1] for x in trace), accepted=len(ok), missed=missed,
                         families=sorted(map(list, fam)), beyond_leaves=sorted(map(list, fam-base)),
                         beyond_history=sorted(map(list, fam-prior)), trace=digest(trace),
                         stops=dict(Counter(str(x[0]) for x in trace)))
    rng = Random(digest([name, seed, 'budget']))
    totals = Counter()
    by_pair = []
    for (r, t), indices in sorted(groups.items()):
        hits = Counter()
        for _ in range(ROUNDS):
            rng.shuffle(indices)
            for arm in ARMS:
                left = 24 << k
                for i in indices:
                    _, bill, h = runs[arm][i]
                    left -= bill
                    if left < 0:
                        break
                    if h:
                        hits[arm] += 1
                        break
        totals.update(hits)
        by_pair.append([r, t, len(indices), sum(bool(oracle[i][2]) for i in indices),
                        [hits[a] for a in ARMS]])
    for arm in ARMS:
        arms[arm]['solved'] = totals[arm]
    return dict(width=k, paths=len(paths), tasks=ROUNDS*len(groups), arms=arms, by_pair=by_pair)


def verdict(panels, fit):
    transfer = [p['arms'] for name, p in panels.items() if name.startswith('transfer')]
    targets = [p['arms'] for name, p in panels.items() if name.startswith('target')]
    totals = {}
    for arm in ARMS:
        method = 'compiled' if arm == 'restored' else arm
        train = fit[method]['development_cost'] if method in ('compiled', 'empirical') else 0
        work = sum(p[arm]['work'] for p in transfer)
        totals[arm] = dict(synthesis=train, execution=work, first=train+work, repeated=train+10*work,
                           solved=sum(p[arm]['solved'] for p in transfer))
    wins = {a: all(totals['compiled'][b] < totals[a][b] for b in ('first', 'repeated'))
            and all(p['compiled']['work'] < p[a]['work'] and
                    p['compiled']['solved'] > p[a]['solved'] for p in transfer)
            for a in ['empirical', 'removed', *FIXED]}
    return dict(confirmed=[sorted(map(list, set(map(tuple, p['compiled']['beyond_history']))
                                      & TARGETS)) for p in targets],
                empirical_match=fit['compiled']['plan'] == fit['empirical']['plan'],
                matched_transfer=totals, superiority=wins, passes=all(wins.values()))
