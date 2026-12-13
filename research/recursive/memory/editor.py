"""Bounded edit choice, with a record of the benefit of earlier byte changes."""
from pathlib import Path
from random import Random
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'discovery'))
from study import (key, canonical, digest, require, fresh, evaluate, rank, episodes,
                   graph_suite, verify, partition, EXPERT, dump, load, hashes)

GENERATIONS, GROUPS, TEST_GROUPS, RUNS = 8, 12, 12, 192
WIDTH_BUDGET = {4: 96, 5: 256}
POLICIES = ('active', 'passive', 'shuffled', 'reset')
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


def prepare(families, draws, seed):
    rows = episodes(4, families, draws, 96, key(seed, 'calibration'))
    pool = fresh(key(seed, 'pupils'))
    scores = rank(evaluate(pool, rows)[:,:,0])
    start = min(range(4), key=scores.__getitem__)
    parent = pool[start]
    deck = slate(parent, key(seed, 'slate'))
    x = features(parent, scores[start], len(rows), deck)
    return rows, parent, deck, x, dict(seed=seed, pool=pool, baseline=scores, start=start)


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


def shuffle(seed, outcomes):
    mixed = list(outcomes)
    Random(key(seed, 'misassign')).shuffle(mixed)
    return mixed


def train(args):
    i, seed = args
    root = key('study-six', seed, i)
    split = partition(root)
    memory = {a:Memory() for a in POLICIES}
    history = []
    for g in range(GENERATIONS):
        memory['reset'] = Memory()
        old = {a:m.weights() for a,m in memory.items()}
        logs = []
        recent = Memory()
        for t in range(GROUPS):
            kid = key(root, 'practice', g, t)
            rows, parent, deck, x, log = prepare(split['train'], 2, kid)
            selections = {a:choose(x, w, True) if a != 'passive' else list(range(TRIES))
                          for a,w in old.items()}
            costs = assess(rows, parent, deck, selections)
            for a, picks in selections.items():
                actual = [costs[j] for j in picks]
                memory[a].add(x[picks], shuffle(kid, actual) if a=='shuffled' else actual)
            picks = selections['active']
            recent.add(x[picks], [costs[j] for j in picks])
            log.update(picks=selections, costs=[[k,*c] for k,c in costs.items()])
            logs.append(log)
        weights = {a:m.weights() for a,m in memory.items()}
        weights['recent'] = recent.weights()
        weights['code'] = memory['active'].weights(False)
        history.append(dict(weights=weights, logs=logs))
    require(history[0]['weights']['active']==history[0]['weights']['passive']
            ==history[0]['weights']['reset'], 'initial trajectories disagree')
    return dict(i=i, split=split, history=history)


def snapshots(run):
    out = {'random':[0]*DIM}
    for g, entry in enumerate(run['history'], 1):
        w = entry['weights']
        out[f'active{g}'] = w['active']
        out[f'passive{g}'] = w['passive']
    for tag in ('shuffled','reset','recent','code'):
        out[tag] = run['history'][-1]['weights'][tag]
    return out


def reference(parent, deck):
    """A fixed heuristic moves one instruction toward the Study 5 best program."""
    def distance(k):
        j, new = deck[k]
        goal = (EXPERT >> (j*8)) & 255
        def loss(b):
            if b>=224 and goal>=224:
                return 0
            return 8*int(TYPES[b]!=TYPES[goal]) + abs(int(DUTY[b//32]-DUTY[goal//32]))
        return loss(new) - loss((parent >> (8*j)) & 255)
    return sorted(range(len(deck)), key=distance)[:TRIES]


def deploy(snap, families, seed):
    rows, parent, deck, x, log = prepare(families, 8, seed)
    picks = {tag:choose(x,w) for tag,w in snap.items()}
    picks['heuristic'] = reference(parent, deck)
    costs = assess(rows, parent, deck, picks)
    base = log['baseline'][log['start']]
    chosen = {a:best(parent,base,deck,slots,costs) for a,slots in picks.items()}
    chosen.update(unedited=parent, cross=EXPERT)
    log.update(picks=picks, costs=[[k,*c] for k,c in costs.items()], selected=chosen)
    return log


def test(args):
    run, seed = args
    i, split = run['i'], run['split']
    root = key('examination', seed, i)
    snap = snapshots(run)
    classrooms = [deploy(snap, split['adapt'], key(root,'fresh',t)) for t in range(TEST_GROUPS)]
    programs = sorted({p for c in classrooms for p in c['selected'].values()})
    ids = {p:j for j,p in enumerate(programs)}
    groups = {a:[ids[c['selected'][a]] for c in classrooms] for a in classrooms[0]['selected']}
    graphs, oracle, edges = graph_suite(key(root,'graphs'), 16, 96)
    rows = [episodes(4,split['held'],8,96,key(root,4)),
            episodes(5,split['held5'],8,256,key(root,5)), graphs]
    wins, scores, footprints = [], {a:[] for a in groups}, []
    for tasks in rows:
        block = evaluate(programs, tasks, oracle)
        footprints.append(digest(block.astype('<u8').tobytes()))
        counts = (block[:,:,0]==0).sum(axis=1).tolist()
        hits = []
        for u,v in zip(*np.where(block[:,:,0]==0)):
            word, first = block[u,v,1:].tolist()
            w,r,s,_,limit = tasks[v]
            require(4<=first<=limit,'hit time')
            if w:
                verify(w,word*2,r,s)
            else:
                es,opt = edges[r]
                require(sum(t for a,b,t in es if ((word*2>>a)^(word*2>>b))&1)==opt, 'cut')
            hits.append([int(u),int(v),word,first])
        wins.append(hits)
        for tag,ps in groups.items():
            scores[tag].append(sum(counts[q] for q in ps)/(len(tasks)*len(ps)))
    return dict(i=i, classrooms=classrooms, programs=programs, rows=rows, graphs=edges,
                wins=wins, footprints=footprints, scores=scores)
