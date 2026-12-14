"""Generate public polynomial fields and screen them before measuring strategies."""
from collections import Counter
from pathlib import Path

from ..integrals.audit import canonical_field, identity, kernel, symbols, word
from ..integrals.fields import (GROUPS, DEGREE, RESERVE, SUPPORTS, ZERO, UNITS, add, cross,
                                digest, encode, form, gradient, monomials, require, signature)

HERE = Path(__file__).resolve().parent
OUT = HERE/'results'

# The table fixes the supports of H, never its coefficients. A three-place
# digit string denotes the powers of x, y and z in a single monomial.
TEMPLATES = (
    ('400 030 002 111', '310 022 201 111 010', '040 003 110 211 001', '301 020 102 111 100 011'),
    ('500 030 002 212 110', '410 023 201 111 001', '050 003 112 310 010', '302 040 003 211 101 100'),
    ('500 040 002 113 101', '401 032 210 121 100', '050 002 221 103 001', '320 004 030 112 011 010'),
    ('600 040 002 312 011', '510 024 201 211 100', '060 004 213 301 001', '402 050 003 121 110 010'),
    ('600 030 004 222 101', '501 033 310 121 001', '060 003 132 202 100', '420 005 020 311 011 010'),
)
# Coefficients in these four cyclic auxiliary fields are drawn independently.
# None uses the separable gradient of the first pilot.
AUX = (
    ('000 010', '000 001', '000 100'),
    ('100 010', '010 001', '001 100'),
    ('000 010 001', '000 001 100', '000 100 010'),
    ('000 020', '000 002', '000 200'),
)


def layout():
    previous = {signature(s) for row in (*SUPPORTS, RESERVE) for s in row}
    keys = set()
    for d, row in zip(DEGREE, TEMPLATES):
        for s in row:
            key = signature(s)
            terms = form(s)
            require(key not in keys | previous and len(set(terms)) == len(terms), 'template alias')
            require(max(map(sum, terms)) == d and any(min(a) > 0 for a in terms), 'wrong shape')
            keys.add(key)
    require(len(keys) == 20, 'public templates')
    return digest([TEMPLATES, AUX, GROUPS, DEGREE])


def instance(seed, group, kind, slot, attempt):
    require(group in GROUPS and kind in range(4) and slot in range(10), 'public panels only')
    g = GROUPS.index(group)
    name = f'{group}-{kind}-{slot}'
    def coefficient(label):
        z = int(digest([seed, name, attempt, label])[:12], 16)
        return (1 if z & 1 else -1)*(1+z//2 % 7)
    h = {a: coefficient(['H', j]) for j, a in enumerate(form(TEMPLATES[g][kind]))}
    b = [{a: coefficient(['B', i, j]) for j, a in enumerate(form(s))}
         for i, s in enumerate(AUX[kind])]
    u = gradient(h)
    if slot >= 8:
        add(u[slot-8], UNITS[slot-7], coefficient('perturb'))
    field = cross(u, b)
    return dict(name=name, group=group, family=f'{group}-{kind}', degree=DEGREE[g],
                field=[encode(c) for c in field], known=[]), encode(h) if slot < 8 else None


def certify(case, planted):
    """Require the exact bounded nullity. A modular upper bound meets a rational lower bound."""
    field = [symbols(p) for p in case['field']]
    terms = [word(a) for a in monomials(case['degree'])]
    n, _ = kernel(field, terms)
    if planted:
        terms_used = identity(field, planted)
        require(any(len(set(w)) == 3 for w in terms_used), 'missing interior monomial')
    if n != int(bool(planted)):
        return 'unexpected_nullity'
    return None


def generate(seed):
    layout()
    seen, rejected, groups = set(), Counter(), {}
    for group in GROUPS:
        accepted = []
        for kind in range(4):
            for slot in range(10):
                for attempt in range(32):
                    case, h = instance(seed, group, kind, slot, attempt)
                    reason = certify(case, h)
                    if not reason:
                        key = canonical_field([symbols(p) for p in case['field']])
                        if key in seen:
                            reason = 'possible_duplicate'
                    if reason:
                        rejected[reason] += 1
                        continue
                    seen.add(key)
                    accepted.append(dict(case=case, planted=h, attempt=attempt))
                    break
                else:
                    raise ValueError('unable to fill public stratum')
        groups[group] = accepted
    return dict(groups=groups, excluded=dict(rejected))
