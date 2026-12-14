"""Discarded pilot. Pass the compiled pilot executable as the only argument."""
import sys
from pathlib import Path
import subprocess, os, random, time, statistics
exe = Path(sys.argv[1]).resolve()

def graph(root, n, k, mu):
    r = random.Random(root)
    colors = [i % k for i in range(n)]
    r.shuffle(colors)
    possible = [(i, j) for i in range(n) for j in range(i) if colors[i] != colors[j]]
    edges = r.sample(possible, int(n * mu / 2))
    return ([0, n, k, len(edges), *sum(map(list, edges), [])], r.getrandbits(63))

def board(root, n, h, rho):
    r = random.Random(root)
    gaps = list(range(1, h + 1))
    banned = [(i, j) for i in range(n) for j in range(n) if r.random() < rho]
    return ([1, n, h, *gaps, len(banned), *sum(map(list, banned), [])], r.getrandbits(63))

def test(cases, progs, cap, span=0):
    jobs = []
    body = [v for p in progs for v in p]
    for data, seed in cases:
        jobs.append(' '.join(map(str, [*data[:3], cap, seed, len(progs), span, *data[3:], *body])))
    proc = subprocess.run([exe], input='\n'.join(jobs) + '\n', capture_output=True, check=True, text=True)
    out = [list(map(int, l.split())) for l in proc.stdout.splitlines()]
    assert len(out) == len(progs) * len(cases)
    return [out[i::len(progs)] for i in range(len(progs))]

def solve(form, n=80, root='explore'):
    start = time.time()
    for f, args, cap in form:
        cases = [f(root + str(i), *args) for i in range(n)]
        y = test(cases, list(controls.values()), cap)
        print(args, cap, ' '.join((f'{k}:{sum((a[0] == 0 for a in v))}' for k, v in zip(controls, y))), flush=True)
    print('duration', time.time() - start)
controls = {'r': (1, 10000, 0, 0, 0, 100, 0, 0, 0, 0), 'greedy': (8, 10000, 0, 0, 0, 0, 0, 0, 0, 0), 'walk': (8, 10000, 0, 0, 0, 100, 0, 0, 0, 0), 'tabu': (8, 10000, 5, 0, 0, 100, 100, 0, 0, 0), 'last': (16, 10000, 9, 0, 0, 100, 100, 0, 0, 0), 'age': (16, 10000, 0, 0, 0, 100, 0, 8, 0, 0), 'fast': (32, 100, 6, 0, 0, 100, 100, 0, 0, 0), 'more': (64, 10000, 10, 0, 0, 100, 100, 0, 0, 0), 'mix': (12, 100, 3, 20, 0, 100, 50, 4, 30, 0)}
rng = random.Random('pilot')
K = [[-1, -2, -3, -4, -5, -8, 4, 8, 16, 32], [0, 0, 0, 1, 25, 50, 90, 100, 130, 200, 500, 100000], [0, 1, 2, 4, 6, 10, 16, 32], [0, 0, 0, 10, 30, 60, 80, 100, 150, 200], [0], [100], [0, 10, 20, 50, 80, 100, 200], [0, -10, -5, -1, 1, 3, 5, 8, 10], [0, 1, 3, 5, 15, 25, 30, 50], [0, 1, -1, -5, -15, -25, -40, -60, 10, 20, 30, 50]]

def new(p=None):
    return tuple((rng.choice(a) if p is None or rng.random() < 0.27 else p[i] for i, a in enumerate(K)))

def bank(n, r):
    return [graph(r + str(i), 55 + i % 5 * 4, k, (2.0 + i % 4 * 0.075) * k) for i in range(n) for k in (3 + i % 3,)]

def learn(root, gens=10):
    top = dict()
    for i in range(gens):
        pop = set(top) | set(controls.values())
        while len(pop) < 65:
            pop.add(new(rng.choice(list(top)) if top and rng.random() < 0.85 else None))
        pop = sorted(pop)
        y = test(bank(55, root + str(i) + '-'), pop, 1900)
        v = {p: sum((2 * (a[0] == 0) + (1 - a[1] / 1900) - a[0] / 10 for a in out)) for p, out in zip(pop, y)}
        top = {x: v[x] for x in sorted(pop, key=lambda k: -v[k])[:10]}
        print(i, round(max(v.values()), 1), next(iter(top)), flush=True)
    y = test(bank(300, root + 'final'), list(top), 1900)
    return [p for a, p in sorted([(sum((b[1] + 1900 * (b[0] != 0) for b in out)), p) for p, out in zip(top, y)])]
extra = {'g2': (-2, 0, 0, 0, 0, 100, 0, 0, 0, 0), 't3': (-3, 0, 4, 0, 0, 100, 15, 0, 0, 0), 't5': (-5, 0, 5, 0, 0, 100, 100, 0, 0, 0), 's4': (-4, 100000, 0, 0, 0, 100, 0, 0, 0, 0)}
controls = {**extra, **controls}
top = learn('probe')
controls = {**extra, **{'p' + str(i): p for i, p in enumerate(top)}}
print(top)
solve([(graph, (66, 4, 8.5), 1900)] + [(board, (n, h, 0.12), k) for n, h, k in [(16, 2, 500), (24, 2, 1900), (32, 2, 3600), (14, 3, 4000), (10, 9, 400), (11, 10, 1800), (12, 11, 8000)]], 65, 'unseen')
import numpy as np
from collections import Counter
standard = (-3, 0, 4, 0, 0, 100, 15, 0, 0, 0)

def observations(kind, n, span, num=1000, maxsteps=14, root='software'):
    cases = []
    density = []
    for i in range(num):
        key = root + str(i) + '/' + str(n)
        r = random.Random(key)
        if kind == 0:
            c = r.randint(3, 8)
            degree = c * (1.15 + 0.079 * c + r.random() * 1.45)
            q = graph(key + 'g', n, c, degree)
            density.append(degree / c)
        else:
            f = r.uniform(0.02, 0.5)
            q = board(key + 'b', n, kind if kind > 0 else n - 1, f)
            density.append(f)
        cases.append(q)
    y = test(cases, [standard], span * maxsteps, span)[0]
    hits = []
    X = []
    for i, row in enumerate(y):
        log = np.array(row[:-n - 5]).reshape((-1, 12))
        x = np.zeros((maxsteps, 12))
        x[1:len(log) + 1] = log
        X.append(x)
        hits.append(len(log) + 1 if row[-n - 5] == 0 else 10000)
    return (np.array(X), np.array(hits), np.array(density))

def study(x):
    X, H, D = x
    print('size', len(H), X.shape[1], [(i, int(np.sum(H <= i))) for i in [1, 2, 4, 8, 14]], 'first avg failure metrics', X[H > 1, 1].mean(0).round(2))
    for ix in np.array_split(np.argsort(D), 4):
        print(' low-high', round(min(D[ix]), 2), [(i, int(np.sum(H[ix] <= i))) for i in [1, 4, 14]], 'start', np.mean(X[ix, 1, 0]).round(2))

def features(x, span):
    X, H, D = x
    n, T, l = X.shape

    def log(a):
        return np.log1p(np.maximum(0, a))
    best, now, age, h1, h2, h3, flat, good, lost, volume, improve, moved = X.transpose(2, 0, 1)
    steps = np.broadcast_to(np.maximum(1, np.arange(T)), (n, T))
    near1 = h1.cumsum(1)
    near2 = h2.cumsum(1)
    near3 = h3.cumsum(1)
    return np.stack([log(best), log(now), log(1 + age / span), log(h1), log(h2), log(h3), log(flat / span * 10), log(good / span * 20), lost / span, log(volume / span), log(improve), log(moved / span * 20), log(steps), log(near1 / steps), log(near2 / steps), log(near3 / steps), log((1 + near1) / (1 + near2)), log((1 + near2) / (1 + near3)), log((1 + near1) / (1 + near3)), log(age), log(moved), log(near1), log(near2), log(near3), np.broadcast_to(D[:, None], (n, T))], axis=2)

def fit(fs, h, horizon=2):
    a = np.arange(fs.shape[1])
    mask = (a > 0) & (h[:, None] > a) & (a <= fs.shape[1] - horizon)
    y = (h[:, None] - a <= horizon)[mask].astype(float)
    raw = fs[mask]
    x = np.column_stack([raw, np.ones(len(y))])
    w = np.zeros(x.shape[1])
    reg = np.eye(len(w)) * 0.5
    for i in range(18):
        p = 1 / (1 + np.exp(-np.clip(x @ w, -50, 50)))
        w += np.linalg.solve(x.T @ ((p * (1 - p))[:, None] * x) + reg, x.T @ (y - p) - reg @ w)
    return w[:-1]

def assess(scores, h, n=24, B=4):
    N, T = scores.shape
    k = N // n
    ix = np.arange(k * n).reshape(k, n)
    use = np.ones((k, n), dtype=int)
    for j in range((B - 1) * n):
        ok = (use < h[ix]) & (use < T)
        value = np.where(ok, scores[ix, np.minimum(use, T - 1)], -10000000000.0)
        take = value.argmax(1)
        use[np.arange(k), take] += ok.any(axis=1)
    return (use >= h[ix]).sum(1)

def evals(x, span, learned, B=4):
    X, h, d = x
    f = features(x, span)
    z = f.transpose(2, 0, 1)
    tests = {'round': -z[12], 'sticky': z[12], 'best': -z[0] - 0.01 * z[12], 'now': -z[1], 'first': -z[0] + 0.01 * z[12], 'close': z[13] - 0.01 * z[0] - 0.0001 * z[12], 'hot': z[3] + z[4] + z[5] - 0.1 * z[0], 'work': -z[9], 'ease': -z[-1], 'combo': -z[-1] * 5 - z[0], 'h1': z[13] * 3 + z[14] * 2 + z[15] - 0.1 * z[0], **{k: f[:, :, :len(w)] @ w for k, w in learned.items()}}
    return {k: int(assess(v, h, B=B).sum()) for k, v in tests.items()}
source = observations(0, 60, 350, 3200, 14, 'learner')
f = features(source, 350)
methods = {f'{k}l': fit(f[:, :, :-1], source[1], k) for k in (1, 3, 9)}
print(np.round(methods['3l'], 3))
for k, n, b in [(0, 68, 400), (2, 16, 120), (2, 24, 200), (2, 32, 320), (-1, 11, 210)]:
    x = observations(k, n, b, 1440, 14, 'fresh')
    print(n, evals(x, b, methods, 4))
