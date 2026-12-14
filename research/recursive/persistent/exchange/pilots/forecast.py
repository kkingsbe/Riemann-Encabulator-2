"""Discarded pilot. Pass the compiled pilot executable as the only argument."""
import sys
import numpy as np, subprocess, math
from random import Random
from statistics import mean
exe = sys.argv[1]

def batch(items, size=16, cap=200000):
    p = subprocess.run([exe], input=''.join((' '.join(map(str, [k, n, size, cap, *r, *a])) + '\n' for k, n, r, a in items)), capture_output=True, text=True, check=True)
    return [list(map(int, line.split())) for line in p.stdout.splitlines()]

def fit(X, Y):
    a = X - X.mean(0)
    b = np.log(Y)
    return np.linalg.solve(a.T @ a + np.eye(a.shape[1]) * 1, a.T @ (b - b.mean()))

def make(r, n, c, low=0.5, high=0.8, lo=2, hi=4):
    q = abs(c)
    rows = [sum((1 << v for v in r.sample(range(q), r.randint(lo, hi)))) for i in range(n)]
    density = r.uniform(low, high)
    mode = r.uniform(-1, 1)
    cuts = r.randrange(1, n)
    shape = [r.random() ** (abs(mode) * 5) for i in range(n)]
    edges = []
    fs = []
    for i in range(n):
        pairs = sorted(range(i), key=lambda j: r.random() * shape[j])[:int(i * density + r.random())]
        edges.append(sum((1 << v for v in pairs)))
        if c < 0:
            for j in pairs:
                v = r.choice(pairs)
                fs.append([i, j, v, 1, 0, 0])
    if c > 0:
        return (0, n, rows, edges)
    return (2, n, rows, [q, len(fs), *sum(fs, [])])

def bx(x):
    return [j for j in range(x.bit_length()) if x >> j & 1]

def census(item):
    kind, n, rows, pred = item
    q = pred[0] if kind else max((r.bit_length() for r in rows))
    sites = list(map(bx, rows))
    if not kind:
        allf = [(i, j, j, 0, 1, 0) for i in range(n) for j in bx(pred[i])]
    else:
        allf = [pred[i:i + 6] for i in range(2, len(pred), 6)]
    av = [math.log(len(s)) for s in sites]
    nom = av.copy()
    load = av.copy()
    d = [0] * n
    var = [0] * n
    local = [{j: 1.0 for j in site} for site in sites]
    for i, u, v, a, b, c in allf:
        den = len(sites[u]) * (1 if u == v else len(sites[v]))
        count = 0
        for x in sites[u]:
            for y in [x] if u == v else sites[v]:
                z = (a * x * y + b * x + c) % q
                if rows[i] >> z & 1:
                    count += 1
                    local[i][z] -= 1 / den
        d[i] += 1
        mu = count / (den * len(sites[i]))
        var[i] += mu ** 2
        nom[i] += math.log(1 - 1 / q)
        load[i] += math.log(max(0.001, 1 - mu))
    col = np.column_stack([av, nom, load, d, var, [sum(((1 - x) ** 2 for x in vals.values())) / len(vals) for vals in local]])
    t = (np.arange(n) + 0.5) / n
    pref = np.cumsum(col, axis=0)
    return np.concatenate([m @ col for m in (np.ones(n), 1 - t, np.clip((1 - t) * 1.6, 0, 1), 1 * (t < 0.5))] + [np.log(np.exp(pref[:, 1:3]).sum(0))])

def runs(n, c, N=1000, seed=482, S=12, **kw):
    r = Random(seed)
    items = [make(r, n, c, **kw) for _ in range(N)]
    samples = batch([(k, n, row, [*a, r.getrandbits(63)]) for k, n, row, a in items], -S)
    h = np.array([u[0] for u in batch(items, 0, 2000000)])
    A = np.zeros((N, S, n + 1))
    for j, s in enumerate(samples):
        i = t = 0
        for x in s[2:]:
            if x:
                A[j, i, t] = x
                t += 1
            else:
                t = 0
                i += 1
        assert i == S
    y = np.array([census(t) for t in items])
    return (A, y, h)

def props(A, y):
    n = A.shape[-1] - 1
    P = np.cumprod(A, axis=2)
    V = P.sum(2) + 1
    alive = A > 0
    K = alive.sum(2)
    L = np.log(V)
    M = A.sum(1) / np.concatenate([np.ones_like(alive[:, :, :1]), alive[:, :, :-1]], axis=2).sum(1).clip(1)
    logavg = np.log(np.cumprod(M, 1).sum(1) + 1)
    z = y.T
    hat = np.log(V.mean(1))
    slope = L.mean(1)
    elapsed = np.log(np.mean(K, 1))
    stats = np.column_stack([hat, slope, L.min(1), L.std(1), L.max(1), np.median(L, 1), logavg, elapsed, K.std(1), np.mean(K == n, 1), np.mean(K, 1), np.log(1 + np.max(P.mean(1), 1)), (A.sum(2) / np.maximum(1, K)).mean(1)])
    X = np.column_stack([stats, z[24:26].T])
    controls = {'mom': z[24], 'overlap': z[25], 'kg': hat, 'geo': slope, 'pop': logavg, 'blend': (hat + z[25]) / 2, 'blend2': (slope + z[25]) / 2, 'mix': (hat + logavg) / 2}
    return (X, controls)

def ev(A, y, h, ws, k=4):
    X, t = props(A, y)
    t.update({str(i): X @ w for i, w in enumerate(ws)})
    t['local'] = X @ fit(X, h)
    t['oracle'] = h

    def score(s):
        return int(np.take_along_axis(h.reshape(-1, 20), s.reshape(-1, 20).argsort(1)[:, :k], 1).sum(1).mean())
    print(np.percentile(h, [10, 50, 90]).astype(int), {i: score(v) for i, v in t.items()}, flush=True)
ws = []
for n, c in [(12, 7), (12, 8), (13, 6), (11, -5), (12, -5), (13, -5), (11, -7), (12, -7)]:
    x = runs(n, c, 1200, lo=3, hi=5)
    if c > 0:
        w = fit(props(x[0], x[1])[0], x[2])
        ws.append(w)
        print(w.round(2))
    print(n, c)
    ev(*x, ws)
