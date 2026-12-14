"""An external testbed. The engine receives only expanded lists of integer polynomials."""
from random import Random
from .core import Meter, add, evaluate, mul, operators, system, term


def plus(*pairs):
    result = {}
    for scale, p in pairs:
        result = add(result, p, scale)
    return result


def product(p, q):
    return mul(p, q, Meter(10**9))


def total(items):
    return plus(*[(1, x) for x in items])


def axes(root, n, groups):
    indexes = list(range(n*groups))
    Random(root).shuffle(indexes)
    vectors = [[term(i) for i in indexes[g*n:(g+1)*n]] for g in range(groups)]

    def arrange(*columns):
        raw = [None]*len(indexes)
        for i, item in zip(indexes, (v for column in columns for v in column), strict=True):
            raw[i] = item
        return raw
    return vectors, arrange


def matrices(root, n, tape=None):
    (x, y, z), arrange = axes(root, n, 3)
    if tape is None:
        s = total(product(b, b) for b in y)
        kick = [add(a, product(b, s)) for a, b in zip(x, y)]
        return system(3*n, [('map', arrange(kick, y, z)),
                            ('map', arrange(y, z, x)),
                            ('map', arrange([add(a, b) for a, b in zip(x, y)], y, z))])
    rng = Random(tape)
    draw = lambda: rng.choice([-3, -2, -1, 1, 2, 3])
    a, b = draw(), draw()
    u, v = [[add(q, r, k) for q, r in zip(p, z)] for k, p in [(a, x), (b, y)]]
    moves = []
    # Joint action of row rotations/reflections and two column shears.
    for j in range(2):
        w = [plus((2+j, q)) for q in z]
        h = draw()
        uu = [add(q, r, h) for q, r in zip(u, v)] if j == 0 else u
        vv = [add(q, r, h) for q, r in zip(v, u)] if j == 1 else v
        xx = [add(q, r, -a) for q, r in zip(uu, w)]
        yy = [add(q, r, -b) for q, r in zip(vv, w)]
        perm = list(range(n))
        if j == 0:
            perm = perm[1:]+perm[:1]
        else:
            perm[0], perm[1] = perm[1], perm[0]
        signs = [rng.choice((-1, 1)) for _ in perm]
        transformed = [[plus((s, p[i])) for s, i in zip(signs, perm)] for p in (xx, yy, w)]
        moves.append(('map', arrange(*transformed)))
    return system(3*n, moves)


def flows(root, n, tape=None):
    (x, y), arrange = axes(root, n, 2)
    X, Y = total(x), total(y)
    if tape is None:
        dx = [plus((1, v), (1, product(v, Y)), (-1, u)) for u, v in zip(x, y)]
        dy = [plus((1, u), (1, product(u, X)), (-2, v)) for u, v in zip(x, y)]
        return system(2*n, [('flow', arrange(dx, dy))])
    rng = Random(tape)
    a, b, c, d, e, f, s, t = [rng.choice([-3, -2, -1, 1, 2, 3]) for _ in range(8)]
    # Spatially varying, directed, conservative exchange between cells.
    def diffuse(group):
        flux = [plus((rng.randint(1, 9), u)) for u in group]
        return [add(flux[i-1], flux[i], -1) for i in range(n)]
    up, down = diffuse(x), diffuse(y)
    xx, yy = product(X, X), product(Y, Y)
    dx, dy = [], []
    for i, (u, v) in enumerate(zip(x, y)):
        dx.append(plus((1, up[i]), (a, v), (b, product(v, Y)), (c, product(v, yy)),
                       (2*s, product(v, X)), (t, product(u, X))))
        dy.append(plus((1, down[i]), (-d, u), (-e, product(u, X)), (-f, product(u, xx)),
                       (-s, product(v, Y)), (-2*t, product(u, Y))))
    return system(2*n, [('flow', arrange(dx, dy))])


def tandem(root, n, tape=None):
    """Two exchanging layers. Their combined state undergoes matrix updates."""
    (a, b), arrange = axes(root+' layers', 3*n, 2)
    values = [add(u, v) for u, v in zip(a, b)]
    source = operators(matrices(root, n, tape))
    if tape is None:
        (x, y, z), order = axes(root, n, 3)
        source.append(('map', order(*[col[1:]+col[:1] for col in (x, y, z)])))
    moves = []
    for _, transform in source:
        nxt = [add(evaluate(p, values, Meter(10**8)), v, -1)
               for p, v in zip(transform, b)]
        moves.append(('map', arrange(nxt, b)))
    flux = [product(s, v) for s, v in zip(values, a if tape is None else b)]
    moves.append(('flow', arrange(flux, [plus((-1, v)) for v in flux])))
    return system(6*n, moves)
