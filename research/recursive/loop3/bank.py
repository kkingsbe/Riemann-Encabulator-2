"""Fresh public systems. Assessment templates are exclusion keys only."""
from functools import lru_cache
from itertools import permutations

from ..deductions.bank import TEMPLATES, certify
from ..integrals.fields import (RESERVE, SUPPORTS, UNITS, ZERO, cross, digest, encode,
                                form, gradient, monomials, require)


def canonical(terms):
    return min(tuple(sorted(tuple(e[i] for i in p) for e in terms))
               for p in permutations(range(3)))


OLD = {canonical(form(s)) for row in (*SUPPORTS, *TEMPLATES, RESERVE) for s in row}
# Sample counts at each total degree. The last stratum has a dense leading form.
SHAPES = ((1, 1, 2, 3), (0, 2, 2, 2, 4), (0, 0, 6, 11), (0, 0, 0, 4, 14))
AUX = (((ZERO, UNITS[1]), (ZERO, UNITS[2]), (ZERO, UNITS[0])),
       ((UNITS[0], UNITS[1]), (UNITS[1], UNITS[2]), (UNITS[2], UNITS[0])),
       (UNITS, UNITS, UNITS),
       (UNITS, UNITS, UNITS))


@lru_cache(None)
def template(seed, position, family):
    """Keep all ten variants of a support together. Odd panels are development."""
    shape = SHAPES[family]
    for attempt in range(128):
        tag = [seed, position, family, attempt]
        terms = []
        for d, size in enumerate(shape, 1):
            if size:
                candidates = [m for m in monomials(d) if sum(m) == d]
                terms.extend(sorted(candidates, key=lambda m: digest([tag, m]))[:size])
        if not any(min(m) for m in terms):
            continue
        sig = canonical(terms)
        if sig not in OLD and all(sig != canonical(template(seed, p, family))
                                  for p in range(1, position)):
            return tuple(terms)
    raise ValueError('support pool exhausted')


def sample(seed, panel, family, slot, attempt):
    terms = template(seed, panel, family)
    tag = [seed, panel, family, slot, attempt]
    def weight(label):
        n = int(digest([tag, label])[:12], 16)
        return (1 if n % 2 else -1)*(1+n//2 % 5)
    poly = {m: weight(['h', m]) for m in terms}
    b = [{m: weight(['b', j, m]) for m in supp} for j, supp in enumerate(AUX[family])]
    a = gradient(poly)
    if slot >= 8:
        # Change an existing derivative coefficient without adding a telltale monomial.
        m = next(m for m in terms if min(m))
        j = slot-8
        key = tuple(x-y for x, y in zip(m, UNITS[j]))
        a[j][key] *= 2
    field = cross(a, b)
    case = dict(degree=len(SHAPES[family]), field=[encode(c) for c in field], known=[])
    return case, encode(poly) if slot < 8 else None


def selected(seed, panel, family, per_family):
    require(type(per_family) is int and 1 <= per_family <= 10, 'sample size')
    return sorted(sorted(range(10), key=lambda i: digest([seed, panel, family, i, 'sample']))
                  [:per_family])


def panel_data(seed, panel, per_family=10):
    require(type(panel) is int and panel > 0, 'public panel')
    for family in range(len(SHAPES)):
        for slot in selected(seed, panel, family, per_family):
            for attempt in range(32):
                case, answer = sample(seed, panel, family, slot, attempt)
                if certify(case, answer) is None:
                    yield dict(panel=panel, family=family, slot=slot, attempt=attempt,
                               case=case, witness=answer)
                    break
            else:
                raise ValueError('uncertified stratum')
