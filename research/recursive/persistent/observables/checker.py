"""Independent kernel for polynomial maps, derivations and dictionary extensions.

The optimizer stores sorted tuples of variable occurrences. This checker only
uses packed exponent vectors. Bounded total degrees rule out digit carries.
"""
from collections import Counter
from hashlib import sha256
from math import prod

from ..library import require

STEP = 6
MAX_DEGREE = (1 << STEP)-1
MAX_DIM = 96


def decode(doc, dim, bound, meter):
    require(type(doc) is list and 0 < dim <= MAX_DIM, 'malformed dimension')
    keys, previous = {}, None
    meter.pay(len(doc))
    for row in doc:
        require(type(row) is list and len(row) == 2, 'malformed term')
        m, c = row
        require(type(m) is list and len(m) <= bound <= MAX_DEGREE and
                all(type(v) is int and 0 <= v < dim for v in m)
                and type(c) is int and 0 < abs(c) < 2**2048, 'invalid term')
        require(sorted(m) == m and (previous is None or previous < m), 'noncanonical term')
        previous = m
        key = sum(1 << (STEP*i) for i in m)
        keys[key] = c
    return keys


def parse(system, meter):
    require(type(system) is dict and set(system) == {'arity', 'actions'}, 'invalid system')
    n = system['arity']
    require(type(n) is int and 0 < n <= MAX_DIM and type(system['actions']) is list
            and 1 <= len(system['actions']) <= 32, 'bad signature')
    result = []
    for op in system['actions']:
        require(type(op) is list and len(op) == 2 and op[0] in ('map', 'flow')
                and type(op[1]) is list and len(op[1]) == n, 'invalid action')
        result.append((op[0], [decode(p, n, 12, meter) for p in op[1]]))
    return result


def factors(k):
    while k:
        unit = 1 << (((k & -k).bit_length()-1)//STEP*STEP)
        yield unit.bit_length()//STEP
        k -= unit


def order(p):
    return max((len(list(factors(k))) for k in p), default=0)


def apply(kind, p, images, meter):
    require(order(p)*max(1, max(map(order, images))) <= MAX_DEGREE, 'unsafe degree')
    values = Counter()
    for k, c in p.items():
        if kind == 'flow':
            for i, count in Counter(factors(k)).items():
                meter.pay(len(images[i]))
                for q, coeff in images[i].items():
                    values[k-(1 << (STEP*i))+q] += c*count*coeff
        else:
            current = {0: c}
            for i in factors(k):
                tmp = Counter()
                meter.pay(len(images[i])*len(current))
                for q, d in images[i].items():
                    for r, b in current.items():
                        tmp[q+r] += d*b
                current = tmp
            meter.pay(len(current))
            values.update(current)
    return {k: v for k, v in values.items() if v}


def regular(features, dim, meter):
    """A full-rank exact Jacobian at one integer point proves independence."""
    for trial in range(3):
        point = [int.from_bytes(sha256(f'{trial},{j}'.encode()).digest()[:2], 'big') % 53-26
                 for j in range(dim)]
        rows = {}
        for p in features:
            row = [0]*dim
            for k, v in p.items():
                indices = list(factors(k))
                meter.pay(len(indices)**2)
                for offset, i in enumerate(indices):
                    row[i] += v*prod(point[x] for x in indices[:offset]+indices[offset+1:])
            for i in range(dim):
                if not row[i]:
                    continue
                if i not in rows:
                    rows[i] = row
                    break
                meter.pay(3*dim)
                row = [x*rows[i][i]-row[i]*y for x, y in zip(row, rows[i])]
        if len(rows) == len(features):
            return True
    return False


def verify_view(source, view, meter):
    meter.phase = 'check_view'
    actual = parse(source, meter)
    require(type(view) is dict and set(view) == {'features', 'reduced'}, 'invalid view')
    induced = parse(view['reduced'], meter)
    items = view['features']
    require(type(items) is list and 0 < len(items) == view['reduced']['arity'] < source['arity']
            and len(actual) == len(induced), 'not a reduction')
    features = [decode(p, source['arity'], 4, meter) for p in items]
    require(regular(features, source['arity'], meter), 'dependent or unproved coordinates')
    for (kind, images), (new_kind, formulas) in zip(actual, induced):
        require(kind == new_kind, 'operator type changed')
        for p, f in zip(features, formulas):
            left = apply(kind, p, images, meter)
            right = apply('map', f, features, meter)
            require(left == right, 'false action in new coordinates')
    return True


def verify_solution(source, doc, meter, bound=4):
    meter.phase = 'check_solution'
    ops = parse(source, meter)
    p = decode(doc, source['arity'], bound, meter)
    require(order(p) > 0, 'constant')
    for kind, images in ops:
        target = p if kind == 'map' else {}
        require(apply(kind, p, images, meter) == target, 'not an invariant')
    return True


def verify_chain(source, views, integrals, meter):
    require(len(integrals) == len(views)+1, 'missing intermediate proof')
    for i, view in enumerate(views):
        verify_view(source, view, meter)
        meter.phase = 'check_lift'
        f = decode(integrals[i+1], view['reduced']['arity'], 4, meter)
        coords = [decode(p, source['arity'], 4, meter) for p in view['features']]
        require(apply('map', f, coords, meter) == decode(integrals[i], source['arity'], 4, meter),
                'unrelated lift')
        source = view['reduced']
    return verify_solution(source, integrals[-1], meter)
