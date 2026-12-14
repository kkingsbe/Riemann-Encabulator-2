"""Closed term selectors. A call always returns another reusable support rule."""
from functools import lru_cache
from itertools import combinations

from .fields import digest, monomials, require

TESTS = ('axis', 'face', 'even', 'top', 'low', 'unit')
OPS = ('or', 'and')


def atom(name, a, degree):
    if name == 'axis':
        return a.count(0) >= 2
    if name == 'face':
        return 0 in a
    if name == 'even':
        return sum(a) % 2 == 0
    if name == 'top':
        return sum(a) == degree
    if name == 'low':
        return sum(a)*2 <= degree
    require(name == 'unit', 'unknown predicate')
    return 1 in a


def pack(bits):
    return sum(1 << i for i, b in enumerate(bits) if b)


class Registry:
    """No code loading. A proof is a typed derivation by set union/intersection."""
    def __init__(self):
        self.entries = {}
        self.base = tuple(self.admit(t, ()) for t in TESTS)

    def admit(self, name, parents):
        require((name in TESTS and not parents) or
                (name in OPS and len(parents) == 2 and all(p in self.entries for p in parents)),
                'instruction or missing dependency')
        entry = dict(rule=name, parents=sorted(parents), type='support-v1')
        key = digest(entry)
        self.entries[key] = entry
        return key

    def reload(self, records):
        for key, entry in records:
            require(key == digest(entry) and set(entry) == {'rule', 'parents', 'type'} and
                    entry['type'] == 'support-v1' and entry['parents'] == sorted(entry['parents']),
                    'corrupt derivation')
            require(key == self.admit(entry['rule'], entry['parents']), 'changed admission')

    def withdraw(self, key):
        require(key in self.entries and key not in self.base, 'withdrawal')
        removed = []
        for k, entry in list(self.entries.items()):
            if k == key or any(p not in self.entries for p in entry['parents']):
                removed.append([k, self.entries.pop(k)])
        return removed

    def expand(self, key, terms, degree):
        require(key in self.entries, 'disabled')
        entry = self.entries[key]
        require(digest(entry) == key, 'integrity')
        op = entry['rule']
        if op in TESTS:
            return pack(atom(op, a, degree) for a in terms), 1
        (x, u), (y, v) = [self.expand(p, terms, degree) for p in entry['parents']]
        return (x | y if op == 'or' else x & y), u+v+1


def trials(registry, keys):
    return [registry.admit(op, pair) for pair in combinations(sorted(keys), 2) for op in OPS]


def universe():
    """Enumerate the whole four-leaf envelope, including both binary tree shapes."""
    registry = Registry()
    base = registry.base
    first = trials(registry, base)
    second = [registry.admit(op, (a, b)) for a in first for b in base for op in OPS]
    for b in second:
        for p in base:
            for op in OPS:
                registry.admit(op, (b, p))
    trials(registry, first)
    return registry


def signatures(registry):
    """A method can be classified without knowing coefficients or outcomes."""
    @lru_cache(None)
    def visit(key):
        e = registry.entries[key]
        if not e['parents']:
            return tuple(pack(atom(e['rule'], a, d) for a in monomials(d))
                         for d in (4, 5, 6)), 1
        (left, u), (right, v) = [visit(p) for p in e['parents']]
        return tuple((x | y if e['rule'] == 'or' else x & y)
                     for x, y in zip(left, right)), u+v+1
    return {key: visit(key) for key in registry.entries}


def flatten(registry, key):
    entry = registry.entries[key]
    if not entry['parents']:
        return entry['rule']
    x, y = [flatten(registry, p) for p in entry['parents']]
    return '('+x+' '+entry['rule']+' '+y+')'
