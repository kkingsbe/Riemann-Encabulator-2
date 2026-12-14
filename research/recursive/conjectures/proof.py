"""Independent admission of universal claims. No application of the search algorithm."""
from functools import lru_cache

from ..scaling.policy import require

# These derivations require the two outside inputs of the full map to matter.
# For a suffix, every attained triple is also attained on an unrestricted input.
RULES = {
    'prefix': {'low': 'single affected window', 'high': 'single affected window'},
    'suffix': {'low': 'substitution at the low input', 'high': 'substitution at the high input',
               'coverage': 'restriction of domain'},
}


@lru_cache(None)
def supports(role):
    """All abstract models. Check each edge lies on a walk out of zero and back."""
    require(role in RULES, 'role')
    out = []
    for mask in range(3, 65536, 2):
        closure = [1 << i for i in range(8)]
        used = 0
        for i in range(16):
            if mask & (1 << i):
                a, b = i // 2, i % 8
                used |= (1 << a) | (1 << b)
                closure[a] |= 1 << b
        if role == 'suffix' and used != 255:
            continue
        for j in range(8):
            for i in range(8):
                if closure[i] >> j & 1:
                    closure[i] |= closure[j]
        if all(not (used >> i & 1) or closure[i] & 1 and closure[0] >> i & 1 for i in range(8)):
            out.append(mask)
    return tuple(out)


def check_words(role, clauses):
    require(clauses and all(type(c) is int and 0 < c < 65536 for c in clauses), 'bad clause')
    models = supports(role)
    require(models and all(m & c for c in clauses for m in models), 'unsupported universal claim')
    # For every literal, a model witnesses failure without it.
    certificates = []
    for c in clauses:
        critical = []
        for i in range(16):
            if c >> i & 1:
                counter = next((m for m in models if m & c == (1 << i)), None)
                require(counter is not None, 'nonminimal claim')
                critical.append([i, counter])
        certificates.append(critical)
    # Exhaustively mark sound clauses by the upward closure of the submitted primes.
    # A mask is refuted iff it is a subset of some model's complement.
    false = bytearray(65536)
    proved = bytearray(65536)
    for m in models:
        false[65535 ^ m] = 1
    for c in clauses:
        proved[c] = 1
    for j in range(16):
        bit = 1 << j
        for x in range(65536):
            if x & bit:
                false[x ^ bit] |= false[x]
                proved[x] |= proved[x ^ bit]
    require(all(a+b == 1 for a, b in zip(false, proved)), 'incomplete proof basis')
    return dict(models=len(models), sound=sum(proved), minimal=len(clauses), witnesses=certificates)


def certify(laws):
    require(set(laws) == set(RULES), 'role inventory')
    proven = {}
    for role, block in laws.items():
        require(len(set(block['proven'])) == len(block['proven']), 'duplicate')
        rules = {atom: RULES[role][atom] for atom in block['atoms'] if atom in RULES[role]}
        proven[role] = dict(rules=rules, words=check_words(role, block['proven']),
                            unknown=[a for a in block['atoms'] if a not in rules])
    return proven
