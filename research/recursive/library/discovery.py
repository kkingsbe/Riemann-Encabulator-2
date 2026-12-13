"""Collect verified coordinates, compile competing libraries and freeze choices."""
from functools import lru_cache
from hashlib import sha256
from random import Random

import numpy as np

from ..codes.truth import REPS, RULES, valid, verify
from ..scaling.bank import banks, episodes
from ..scaling.policy import canonical, digest, key, require
from .native import scan, solve
from .tools import chains, expand, split

ARMS = ('growing', 'frozen', 'random', 'memory', 'composition', 'blocked')
SIZE, SLOTS = 8, 160


@lru_cache(None)
def domain():
    return tuple(f for f in range(2, 65536, 2) if valid(4, f))


def rank(laws, order):
    def priority(f):
        return -len({REPS[r] for r, _ in laws[f]}), -len(laws[f])
    return sorted((f for f in dict.fromkeys(order) if f in laws), key=priority)


def rows(families, n, seed):
    return [(6, r, s, tape, 512) for r, s, tape in episodes(banks()[1][6], families, n, seed)]


def evaluate(fs, tasks):
    # Every call resets the population, age and tape. Only compiled tables cross.
    prefixes = [[v >> 1 for v in expand(5, f)] for f in fs]
    values = solve(tasks, prefixes)
    return dict(zip([0, *fs], values, strict=True))


def record(values):
    return dict(hit=int((values[:, 0] == 0).sum()), loss=int(values[:, 0].sum()),
                hash=sha256(values.astype('<u8').tobytes()).hexdigest())


def checkpoint(dev, seed):
    rules = [r for r in RULES if REPS[r] in dev]
    stream = list(domain())
    Random(key(seed, 'A')).shuffle(stream)
    laws = scan(4, stream, rules)
    require(len(laws) > SIZE, 'insufficient certified parents')
    initial = list(laws)[:SIZE]
    tie = list(laws)
    Random(key(seed, 'tie')).shuffle(tie)
    order = rank(laws, tie)
    victim = next((f for f in order[:SIZE] if f not in initial), None)
    sample = Random(key(seed, 'random')).sample(list(laws), SIZE)

    # Ordinary search with memory gets the same opportunity to export B.
    bank = banks()[1][5]
    rng = Random(key(seed, 'memory'))
    available = sorted(set(bank) & set(dev))
    direct = [(5, *rng.choice(bank[rng.choice(available)]), rng.getrandbits(64), 256)
              for _ in range(SLOTS)]
    raw = solve(direct)[0].tolist()
    memory = []
    for (_, r, s, _, _), (cost, winner, _) in zip(direct, raw):
        if cost == 0:
            verify(5, winner*2, r, s)
            memory.append(winner*2)
    saved = list(dict.fromkeys(memory))
    known = scan(5, saved, rules) if saved else {}
    menu = [row for row in chains(5) if row[0][2] in rules and row[1][2] in rules]
    require(any(ok for _, _, _, ok in menu), 'no compatible chains')
    state = dict(seed=seed, rules=rules, stream=digest(stream), A=list(laws.items()),
                 initial=initial, order=order, random=sample, victim=victim,
                 direct=raw, memory=list(known.items()), composition=menu)
    return state


def propose(cp, arm):
    """Start before first expansion. Do not reuse any descendant of the other run."""
    if arm == 'memory':
        return [], [w*2 if not loss else 0 for loss, w, _ in cp['direct']]
    if arm == 'composition':
        menu = [c[1] if ok else 0 for _, _, c, ok in cp['composition']]
        return [], [menu[j % len(menu)] for j in range(SLOTS)]
    if arm == 'frozen':
        active = cp['initial']
    elif arm == 'random':
        active = cp['random']
    else:
        block = cp['victim'] if arm == 'blocked' else None
        active = [f for f in cp['order'] if f != block][:SIZE]
    return active, [g for f in active for g in expand(4, f)]


def branch(cp, arm, tune, guard):
    active, proposals = propose(cp, arm)
    require(len(proposals) == SLOTS, 'proposal count')
    distinct = list(dict.fromkeys(f for f in proposals if f))
    laws = scan(5, distinct, cp['rules']) if distinct else {}
    choices = rank(laws, proposals)
    saved = dict(cp['memory'])
    choices += [f for f in rank(saved, saved) if f not in laws]
    slate = choices[:SIZE]
    # A short slate spends its unused calls repeating the first entry or parent.
    scores = evaluate(slate, tune)
    best = min(slate, key=lambda f: (-record(scores[f])['hit'], record(scores[f])['loss'])) if slate else 0
    validation = evaluate([best] if best else [], guard)
    accepted = record(validation[best])['hit'] > record(validation[0])['hit']
    slot = proposals.index(best) if best in laws else None
    parent = active[slot//20] if active and slot is not None else None
    return dict(active=active, proposals=proposals, B=list(laws.items()),
                slate=slate, tune=[[f, record(v)] for f, v in scores.items()],
                best=best, slot=slot, parent=parent, accepted=accepted,
                guard=[record(validation[0]), record(validation[best])])


def train(args):
    i, master = args
    seed = key(master, i)
    groups = split(key(seed, 'split'))
    cp = checkpoint(groups['dev'], seed)
    tune = rows(groups['tune'], 6, key(seed, 'tune'))
    guard = rows(groups['guard'], 16, key(seed, 'guard'))
    methods = {a: branch(cp, a, tune, guard) for a in ARMS}
    restored = branch(cp, 'growing', tune, guard)
    require(canonical(restored) == canonical(methods['growing']), 'restoration failed')
    require(cp['victim'] not in methods['blocked']['active'], 'blocking failed')
    return dict(i=i, groups=groups, checkpoint=cp, methods=methods, restore=digest(restored))
