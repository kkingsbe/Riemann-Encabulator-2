"""Study 6C training and one-edit deployment with a second starting population.

The pure VM helpers, features, ridge fit and design calculation below are
adapted from discovery/{core,study}.py and memory/{editor,information}.py.
Keep the historical files byte-identical for their archived provenance checks.
"""
from hashlib import sha256
import json
from random import Random

import numpy as np

from .bank import banks, episodes, split
from .native import evaluate

ARMS = ('focused', 'coverage', 'frozen', 'passive')
GENERATIONS, GROUPS = 8, 12
SLATE, TRIES = 64, 8
# The fraction of calls for probabilistic guards, and a fixed coarse estimate
# for stall, progress and last-half guards. No interpreter state is read.
DUTY = np.array([8, 4, 2, 1, 4, 2, 4, 0])
# 2 operand-independent flips and 6 other transformations with 4 inputs each.
TYPES = np.array([b % 8 if b % 8 < 2 else 2 + (b % 8 - 2)*4 + (b//8)%4
                  for b in range(256)])
BASIS = np.eye(26, dtype=np.int64)[TYPES] * DUTY[np.arange(256)//32, None]
GUARD = np.eye(8, dtype=np.int64)[np.arange(256)//32]*4
CODE_DIM, DIM = 26*3 + 8, 26*5 + 8
PENALTY = 24*64  # 24 observations of a full-strength feature
WEIGHT = 1000000


def slate(program, seed):
    """Each method can inspect exactly the same 64 distinct, nonidentity edits."""
    rng = Random(seed)
    deck = []
    seen = set()
    while len(deck) < SLATE:
        j, value = rng.randrange(8), rng.randrange(256)
        old = (program >> (8*j)) & 255
        if old == value or (j, value) in seen:
            continue
        seen.add((j, value))
        deck.append((j, value))
    return deck


def change(program, j, value):
    return (program & ~(255 << (8*j))) | (value << (8*j))


def features(program, before, n, deck):
    """Features use code and a baseline calibration score. No trial edit outcomes."""
    b = np.frombuffer(program.to_bytes(8, 'little'), dtype=np.uint8)
    where, new = np.asarray(deck).T
    old = b[where]
    delta = BASIS[new] - BASIS[old]
    # Normalize inputs onto small signed integers. Count whether the program
    # already has another flip, and whether the changed instruction runs early.
    flip = BASIS[b, :2].sum() - BASIS[old, :2].sum(axis=1)
    parity = np.where(flip >= 8, 1, -1)
    early = np.where(where < 2, 1, -1)
    misses, loss = before
    success = np.clip(round(8*(n-misses)/n)-2, -2, 2)
    residual = np.clip(round(loss/n)-4, -2, 2)
    return np.column_stack([delta, GUARD[new]-GUARD[old], delta*early[:,None],
                            delta*parity[:,None], delta*success, delta*residual])


def choose(x, weights, exploring=False):
    prediction = x @ np.asarray(weights, dtype=np.int64)
    keep = 2 if exploring else 0
    return list(range(keep)) + (np.argsort(-prediction[keep:], kind='stable')[:TRIES-keep]+keep).tolist()


def assess(rows, parent, deck, selections):
    """Repeated evaluations share work only if the program and its tape match."""
    used = sorted({k for picks in selections.values() for k in picks})
    costs = rank(evaluate([change(parent, *deck[k]) for k in used], rows)[:,:,0])
    return dict(zip(used, costs, strict=True))


def best(parent, baseline, deck, picks, costs):
    k = min(picks, key=costs.__getitem__)
    return change(parent, *deck[k]) if costs[k] < baseline else parent


class Memory:
    """Persistent sufficient statistics for within-population ridge regression."""
    def __init__(self):
        self.gram = np.zeros((DIM,DIM), dtype=np.int64)
        self.rhs = np.zeros(DIM, dtype=np.int64)

    def add(self, x, outcomes):
        # Pair each edit's feature vector with its own measured quality.
        # Within-group centering eliminates additive differences in difficulty.
        y = np.asarray([-64*m-r for m,r in outcomes], dtype=np.int64)
        centered = TRIES*x - x.sum(axis=0)
        self.gram += centered.T @ x
        self.rhs += centered.T @ y

    def weights(self, use_scores=True):
        d = DIM if use_scores else CODE_DIM
        a = self.gram[:d,:d] + np.eye(d, dtype=np.int64)*PENALTY*TRIES
        vals = np.linalg.solve(a, self.rhs[:d])
        return np.rint(vals*WEIGHT).astype(np.int64).tolist() + [0]*(DIM-d)


def precision_inverse(memory):
    p = memory.gram/TRIES + np.eye(DIM)*PENALTY
    return np.linalg.inv(p)


def design(x, inverse, weights=None):
    """Two random anchors then greedy log determinant gains on centered features.

    All candidates are available to coverage and static. Focused uses the 31
    highest predicted candidates after excluding the anchors. No labels of the
    current group are available. The kernel is only 64 by 64.
    """
    avail = np.arange(2,SLATE)
    if weights is not None:
        est = x[2:] @ np.array(weights,dtype=np.int64)
        avail = np.argsort(-est,kind='stable')[:len(avail)//2] + 2
        avail.sort()
    kernel = (x @ inverse) @ x.T
    order = [0]
    while len(order)<TRIES:
        n = len(order)
        # Center at the running mean, including the uncertainty of that mean.
        v = kernel[order].mean(axis=0)
        variances = np.diag(kernel) - 2*v + v[order].mean()
        if n==1:
            pick = 1
        else:
            pick = int(avail[np.argmax(np.rint(variances[avail]*1e10))])
            avail = avail[avail!=pick]
        # Sherman-Morrison correction for the newly added centered observation.
        q = kernel[:,pick]-v
        kernel -= np.outer(q,q)/((n+1)/n+variances[pick])
        order.append(pick)
    return order


def assemble(*ops):
    if len(ops)>8:
        raise ValueError('at most 8 instructions')
    return int.from_bytes(bytes(ops+(224,)*(8-len(ops))),'little')


def rank(cost):
    return list(zip((cost!=0).sum(axis=-1).tolist(),cost.sum(axis=-1).tolist()))


def fresh(k):
    # A compulsory bit flip and 1 to 5 extra live instructions in random order.
    # The mandatory flip has no preferred position.
    rng=Random(k)
    group=[]
    while len(group)<4:
        active=[0]+[rng.randrange(224) for _ in range(rng.randint(1,5))]
        rng.shuffle(active)
        p=assemble(*active)
        if p not in group:
            group.append(p)
    return group


def graph_suite(seed,n,budget):
    # Vertex zero fixes the complement symmetry. An exhaustive oracle supplies
    # the exact deficit, never the optimum partition, to the private evaluator.
    rng=Random(seed)
    cuts=np.arange(32768,dtype=np.uint32)<<1
    graphs=[]
    costs=[]
    rows=[]
    for i in range(n):
        es={(rng.randrange(j),j) for j in range(1,16)}
        while len(es)<36:
            es.add(tuple(sorted(rng.sample(range(16),2))))
        edges=[(a,b,rng.randint(1,7)) for a,b in sorted(es)]
        value=np.zeros(len(cuts),dtype=np.uint32)
        for a,b,w in edges:
            value+=w*(((cuts>>a)^(cuts>>b))&1)
        costs.append(value.max()-value)
        graphs.append([edges,int(value.max())])
        rows.append((0,i,0,rng.getrandbits(64),budget))
    return rows, np.asarray(costs,dtype=np.uint16), graphs


EXPERT = assemble(11, 0, 64)
# Four fixed variants of crossover plus one mandatory flip, with a
# different probability of an extra flip. Include the direct reference.
STRONG = [EXPERT, assemble(11, 0), assemble(11, 0, 32), assemble(11, 0, 96)]


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'))+'\n').encode()


def digest(value):
    return sha256(canonical(value)).hexdigest()


def key(*args):
    return int(digest(args)[:16], 16)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def prepare(families, draws, seed, strong=False):
    _, full, _ = banks()
    tape = episodes(full[4], families, draws, key(seed, 'calibration'))
    rows = [(4, *row, 96) for row in tape]
    pool = STRONG if strong else fresh(key(seed, 'pupils'))
    scores = rank(evaluate(pool, rows)[:, :, 0])
    start = min(range(4), key=scores.__getitem__)
    parent = pool[start]
    deck = slate(parent, key(seed, 'slate'))
    x = features(parent, scores[start], len(rows), deck)
    return rows, parent, deck, x, scores


def train(args):
    i, seed = args
    root = key('study7-fit', seed, i)
    sets = split(key(root, 'families'))
    mem = {a: Memory() for a in ARMS}
    history = []
    frozen = None
    for g in range(GENERATIONS):
        logs = []
        cov = {a: precision_inverse(mem[a]) for a in ARMS if a != 'passive'}
        weights = mem['focused'].weights()
        for j in range(GROUPS):
            kid = key(root, g, j)
            rows, parent, deck, x, base = prepare(sets['train'], 2, kid)
            first = list(range(TRIES))
            picks = dict.fromkeys(ARMS, first)
            if g:
                picks = dict(focused=design(x, cov['focused'], weights),
                             coverage=design(x, cov['coverage']),
                             frozen=design(x, cov['frozen'], frozen), passive=first)
            costs = assess(rows, parent, deck, picks)
            for a, ids in picks.items():
                require(len(ids) == len(set(ids)) == TRIES and ids[:2] == [0, 1], 'training budget')
                mem[a].add(x[ids], [costs[k] for k in ids])
            logs.append([parent, base, picks, sorted(costs.items())])
        after = {a: m.weights() for a, m in mem.items()}
        if not g:
            frozen = after['focused']
            require(all(w == frozen for w in after.values()), 'unequal starts')
        history.append(digest([logs, after]))
    return dict(i=i, split=sets, history=history, weights=after)


def deploy(weights, families, seed, strong):
    rows, parent, deck, x, scores = prepare(families, 8, seed, strong)
    picks = {a: choose(x, weights[a]) for a in ARMS}
    costs = assess(rows, parent, deck, picks)
    selected = {a: best(parent, min(scores), deck, ids, costs) for a, ids in picks.items()}
    selected.update(unedited=parent, expert=EXPERT)
    return dict(selected=selected, trace=digest([scores, picks, sorted(costs.items())]))
