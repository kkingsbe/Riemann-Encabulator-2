"""Public template split. Only integer coefficients, a subset of the rationals."""
from hashlib import sha256
from itertools import permutations, product
from functools import lru_cache
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE/'results'
ZERO = (0, 0, 0)
UNITS = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
GROUPS = ('dev1', 'dev2', 'check2', 'dev3', 'check3')
DEGREE = (4, 5, 5, 6, 6)
# Each line supplies four independent support templates. The final column
# receives a known linear first integral. Digits are exponents of x,y,z.
SUPPORTS = (
    ('300 030 003 111', '400 040 002 110', '210 021 102 100 010', '220 012 101 001'),
    ('500 050 005 311 122', '400 030 002 210 101', '320 021 102 110 100', '401 130 002 011 100'),
    ('410 032 203 221', '500 020 003 011 100', '310 022 103 200 010', '230 014 101 020 001'),
    ('600 060 006 222 411', '600 040 002 220 101', '420 031 103 110 001', '501 140 012 200 010'),
    ('510 042 204 321', '600 050 003 110 011 001', '330 024 201 120 010', '411 150 003 210 100'),
)
# Commit to descriptions alone. No assessment coefficients or seed in this pilot.
RESERVE = ('402 240 033 114', '500 060 002 210 101 011',
           '510 032 104 220 001', '330 015 201 010 002')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(',', ':'))+'\n').encode()


def digest(obj):
    return sha256(canonical(obj)).hexdigest()


def read(file):
    return json.loads(file.read_bytes())


def encode(poly):
    return [[*a, c] for a, c in sorted(poly.items()) if c]


def decode(items):
    require(all(len(item) == 4 and all(type(i) is int and i >= 0 for i in item[:3])
                and type(item[3]) is int and item[3] for item in items), 'bad polynomial')
    poly = {tuple(e[:3]): e[3] for e in items}
    require(encode(poly) == items or encode(poly) == list(items), 'noncanonical polynomial')
    return poly


@lru_cache(None)
def monomials(d):
    return tuple(sorted((a for a in product(range(d+1), repeat=3) if 0 < sum(a) <= d),
                        key=lambda a: (sum(a), a)))


def add(out, key, c):
    out[key] = out.get(key, 0)+c
    if not out[key]:
        del out[key]


def multiply(a, b):
    out = {}
    for x, c in a.items():
        for y, v in b.items():
            add(out, tuple(i+j for i, j in zip(x, y)), c*v)
    return out


def gradient(poly):
    return [{tuple(v-w for v, w in zip(e, u)): c*e[j]
             for e, c in poly.items() if e[j]} for j, u in enumerate(UNITS)]


def cross(a, b):
    result = []
    for i, j in ((1, 2), (2, 0), (0, 1)):
        component = multiply(a[i], b[j])
        for key, c in multiply(a[j], b[i]).items():
            add(component, key, -c)
        result.append(component)
    return result


def form(s):
    return [tuple(map(int, m)) for m in s.split()]


def signature(s):
    return min(tuple(sorted(tuple(e[i] for i in p) for e in form(s)))
               for p in permutations(range(3)))


def layout():
    keys = [signature(s) for row in (*SUPPORTS, RESERVE) for s in row]
    require(len(keys) == len(set(keys)) == 24, 'template alias')
    for row, d in zip(SUPPORTS, DEGREE):
        require(all(max(map(sum, form(s))) <= d for s in row), 'degree')
    return dict(groups=list(GROUPS), degrees=list(DEGREE), supports=SUPPORTS,
                reserve=RESERVE, templates=len(keys))


def make(group, kind, index, seed):
    require(group in GROUPS and kind in range(4) and index in range(10), 'public cases only')
    row = GROUPS.index(group)
    name = f'{group}-{kind}-{index}'
    def coeff(label):
        z = int(digest([seed, name, label])[:12], 16)
        return (1 if z & 1 else -1)*(1+(z//2) % 7)
    hidden = {e: coeff(['H', j]) for j, e in enumerate(form(SUPPORTS[row][kind]))}
    a = gradient(hidden)
    known = {}
    if kind == 3:
        known = {e: coeff(['J', j]) for j, e in enumerate(UNITS)}
        b = gradient(known)
    else:
        b = []
        for i in range(3):
            terms = ((ZERO, UNITS[i]), (UNITS[i], UNITS[(i+1) % 3]),
                     (ZERO, tuple(2*x for x in UNITS[(i+1) % 3])))[kind]
            b.append({e: coeff(['B', i, j]) for j, e in enumerate(terms)})
    # Two independent perturbations per template. Preserve J when present.
    if index >= 8:
        add(a[index-8], UNITS[index-7], coeff('perturb'))
    field = cross(a, b)
    case = dict(name=name, group=group, family=f'{group}-{kind}', degree=DEGREE[row],
                field=[encode(c) for c in field], known=encode(known))
    # The solver only receives the three public mathematical inputs.
    return case, encode(hidden) if index < 8 else None


def generate(seed):
    layout()
    return [make(g, k, j, seed) for g in GROUPS for k in range(4) for j in range(10)]
