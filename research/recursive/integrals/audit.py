"""Independent differentiation, modular rank certificates and duplicate screening."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from itertools import combinations_with_replacement, permutations
from pathlib import Path

from .fields import HERE, OUT, digest, generate, read, require
from .run import read_data, validate, write

P = 1000003


def word(a):
    return tuple(i for i in range(3) for _ in range(a[i]))


def symbols(poly):
    out = {}
    for row in poly:
        require(len(row) == 4 and all(type(a) is int and a >= 0 for a in row[:3])
                and type(row[3]) is int and row[3] != 0, 'bad coefficient')
        w = word(row)
        require(w not in out, 'repeated coefficient')
        out[w] = row[3]
    return out


def derivative(field, w):
    # Differentiate by deleting each occurrence of a letter, once per occurrence.
    out = Counter()
    for j, i in enumerate(w):
        rest = w[:j]+w[j+1:]
        for m, c in field[i].items():
            out[tuple(sorted(rest+m))] += c
    return {m: c for m, c in out.items() if c}


def identity(field, expression):
    terms = symbols(expression)
    require(terms and () not in terms, 'zero or constant witness')
    total = Counter()
    for w, a in terms.items():
        for m, c in derivative(field, w).items():
            total[m] += c*a
    require(not any(total.values()), 'identity mismatch')
    return terms


def reduce_rows(rows):
    """Unit pivots modulo P. A modular nonzero minor is nonzero over Q."""
    pivots = {}
    for row in rows:
        v = {i: c % P for i, c in row.items() if c % P}
        while v:
            j = min(v)
            if j not in pivots:
                scale = pow(v[j], -1, P)
                pivots[j] = {i: c*scale % P for i, c in v.items()}
                break
            scale = v[j]
            for i, c in pivots[j].items():
                z = (v.get(i, 0)-scale*c) % P
                if z:
                    v[i] = z
                else:
                    v.pop(i, None)
    return pivots


def kernel(field, terms):
    equations = defaultdict(dict)
    for i, w in enumerate(terms):
        for m, c in derivative(field, w).items():
            equations[m][i] = c
    pivots = reduce_rows(equations.values())
    free = [i for i in range(len(terms)) if i not in pivots]
    dual = [{} for w in terms]
    for j, i in enumerate(free):
        dual[i][j] = 1
    for i in sorted(pivots, reverse=True):
        v = Counter()
        for k, c in pivots[i].items():
            if k != i:
                for j, a in dual[k].items():
                    v[j] -= c*a
        dual[i] = {j: a % P for j, a in v.items() if a % P}
    return len(free), [(i, row) for i, row in enumerate(dual) if row]


def reject(nullity, dual, mask):
    # If setting every omitted coordinate to zero kills the entire modular
    # nullspace, the selected columns have full rank, also in characteristic 0.
    constraints = [v for i, v in dual if not (mask >> i & 1)]
    return len(reduce_rows(constraints)) == nullity


@lru_cache(None)
def factors(n):
    require(n > 0, 'nonzero magnitude')
    out = {}
    p = 2
    while n > 1:
        if n % p == 0:
            out[p] = out.get(p, 0)+1
            n //= p
        else:
            p += 1
    return out


def invariant(field, perm):
    """Coordinate/time scaling invariants of the absolute coefficients."""
    rows = sorted((perm[i], tuple(sorted(perm[t] for t in w)), abs(c))
                  for i, component in enumerate(field) for w, c in component.items())
    support = tuple((i, w) for i, w, c in rows)
    pivots, residuals = {}, []
    for i, w, c in rows:
        left = [Fraction(1)]+[Fraction(w.count(j)-(j == i)) for j in range(3)]
        right = {p: Fraction(e) for p, e in factors(c).items()}
        for j, (a, b) in pivots.items():
            k = left[j]
            if k:
                left = [x-k*y for x, y in zip(left, a)]
                for p, v in b.items():
                    right[p] = right.get(p, 0)-k*v
        if any(left):
            j = next(j for j, a in enumerate(left) if a)
            pivots[j] = ([v/left[j] for v in left], {p: v/left[j] for p, v in right.items()})
        else:
            residuals.append(tuple(sorted((p, v) for p, v in right.items() if v)))
    return support, tuple(residuals)


def canonical_field(field):
    return min(invariant(field, perm) for perm in permutations(range(3)))


def check_row(row, tally):
    case = row['case']
    field = [symbols(p) for p in case['field']]
    terms = [w for j in range(1, case['degree']+1)
             for w in combinations_with_replacement((2, 1, 0), j)]
    terms = sorted((tuple(sorted(w)) for w in terms),
                   key=lambda w: (len(w), w.count(0), w.count(1)))
    if case['known']:
        j = identity(field, case['known'])
        require((0,) in j and all(len(t) == 1 for t in j), 'linear premise')
        terms = [w for w in terms if any(w)]
        tally['known'] += 1
    if row['planted']:
        identity(field, row['planted'])
        tally['constructed'] += 1
    require(len(terms) == row['n'], 'basis width')
    position = {w: i for i, w in enumerate(terms)}
    free, dual = kernel(field, terms)
    whole = (1 << len(terms))-1
    checked = {}
    for label, records in [('full', row['full']), ('restricted', row['probes'])]:
        for key, item in records.items():
            mask = whole if label == 'full' else int(key)
            require(0 <= mask <= whole, 'mask width')
            require(item['work'] == mask.bit_count()+sum(item[n] for n in
                    ('build', 'reduce', 'eliminate', 'verify')), 'work sum')
            if item['answer']:
                h = digest(item['answer'])
                if h not in checked:
                    checked[h] = identity(field, item['answer'])
                require(all(w in position and (mask >> position[w]) & 1 for w in checked[h]),
                        'invalid support or novelty')
                tally[label+'_yes'] += 1
            else:
                require(reject(free, dual, mask), 'inconclusive rank certificate')
                tally[label+'_no'] += 1
            if label == 'full':
                require(bool(item['answer']) == row['exists'], 'decision')
    return canonical_field(field), free


def audit(out):
    identity_hash = validate(out)
    summary = read(out/'summary.json')
    seed = read(out/'seed.json')
    data = read_data(out)
    require(digest(data) == summary['evidence'] and seed == summary['draw'] and
            seed['lock'] == identity_hash, 'pilot binding')
    cases = {c['name']: (c, p) for c, p in generate(seed['public_seed'])}
    require(len(cases) == 200, 'field count')
    seen, tallies, nullities = set(), Counter(), Counter()
    for g, rows in data.items():
        for row in rows:
            case = row['case']
            require(case['group'] == g and cases.pop(case['name']) == (case, row['planted']),
                    'unexpected field')
            signature, dimension = check_row(row, tallies)
            require(signature not in seen, 'possible scaled or renamed duplicate')
            seen.add(signature)
            nullities[str(dimension)] += 1
    require(not cases, 'incomplete audit')
    return dict(fields=len(seen), counts=dict(tallies), modular_nullities=dict(nullities),
                prime=P, summary=digest(summary), source=sha256((HERE/'audit.py').read_bytes()).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    dest = parser.parse_args().out
    report = audit(dest)
    file = dest/'audit.json'
    if file.exists():
        require(read(file) == report, 'audit drift')
    else:
        write(file, report)
    print(report)
