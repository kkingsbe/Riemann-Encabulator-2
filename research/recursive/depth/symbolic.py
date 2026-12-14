"""Ordered binary decision diagrams for exact sliding maps, low input bit first."""
from dataclasses import dataclass
from hashlib import sha256

from ..codes.truth import REPS, RULES, verify
from ..scaling.policy import require

MAX_WIDTH = 96


class Capacity(RuntimeError):
    """A resource stop leaves an open frontier. Never treat it as a rejection."""


@dataclass(frozen=True, slots=True)
class Map:
    k: int
    r: int
    t: int
    h: int


class Diagram:
    """0 and 1 are terminals. All other IDs are local to this unique table."""

    def __init__(self):
        self.nodes = [(1000, 0, 0), (1000, 1, 1)]
        self.unique = {}
        self.shifts = {}
        self.ops = {}
        self.masks = [0, 0]
        self.fingerprints = {i: sha256(bytes([i])).digest() for i in (0, 1)}
        self.work = 0
        self.rules = {}

    def node(self, i, lo, hi):
        if lo == hi:
            return lo
        key = i, lo, hi
        root = self.unique.get(key)
        if root is None:
            if len(self.nodes) >= 1_500_000:
                raise Capacity('diagram nodes')
            require(0 <= i < min(self.nodes[lo][0], self.nodes[hi][0]), 'variable order')
            root = self.unique[key] = len(self.nodes)
            self.nodes.append(key)
            self.masks.append((1 << i) | self.masks[lo] | self.masks[hi])
        return root

    def table(self, width, bits):
        require(type(bits) is int and 1 <= width <= 6 and 0 <= bits < 1 << (1 << width),
                'truth table')
        layer = [(bits >> x) & 1 for x in range(1 << width)]
        for i in reversed(range(width)):
            half = len(layer) // 2
            layer = [self.node(i, layer[j], layer[j+half]) for j in range(half)]
        return layer[0]

    def admit(self, k, bits, r, t):
        require(all(type(z) is int for z in (k, bits, r, t)) and 2 <= k <= 6,
                'premise format')
        require(verify(k, bits, r, t), 'premise')
        return Map(k, r, t, self.table(k, bits))

    def shift(self, h, offset):
        self.work += 1
        if h < 2 or not offset:
            return h
        key = h, offset
        res = self.shifts.get(key)
        if res is None:
            i, lo, hi = self.nodes[h]
            res = self.shifts[key] = self.node(i+offset, self.shift(lo, offset),
                                              self.shift(hi, offset))
        return res

    def choose(self, test, yes, no):
        """Canonical Boolean if-then-else by splitting on the earliest variable."""
        self.work += 1
        if test == 1 or yes == no:
            return yes
        if test == 0:
            return no
        if yes == 1 and no == 0:
            return test
        key = test, yes, no
        res = self.ops.get(key)
        if res is None:
            if len(self.ops) >= 1_500_000:
                raise Capacity('diagram operations')
            x, y, z = self.nodes[test], self.nodes[yes], self.nodes[no]
            i = min(x[0], y[0], z[0])
            low = self.choose(x[1] if x[0] == i else test,
                              y[1] if y[0] == i else yes, z[1] if z[0] == i else no)
            high = self.choose(x[2] if x[0] == i else test,
                               y[2] if y[0] == i else yes, z[2] if z[0] == i else no)
            res = self.ops[key] = self.node(i, low, high)
        return res

    def substitute(self, inner, outer):
        cache = {0: 0, 1: 1}

        def visit(h):
            self.work += 1
            if h not in cache:
                i, lo, hi = self.nodes[h]
                cache[h] = self.choose(self.shift(inner, i), visit(hi), visit(lo))
            return cache[h]
        return visit(outer)

    def shape(self, m):
        """The support of a reduced diagram is exactly its essential variables."""
        k, h = m.k, m.h
        require(2 <= k <= MAX_WIDTH and self.masks[h] < 1 << k, 'width')
        require(m.r in RULES and m.t in RULES and REPS[m.r] != REPS[m.t], 'rule pair')
        z = h
        while z > 1:
            z = self.nodes[z][1]
        require(z == 0, 'normalization')
        if not (self.masks[h] & 1 and self.masks[h] >> (k-1)):
            return 'endpoint'
        # A nonzero subdiagram has a satisfying assignment.
        regions = [1]
        for offset in range(3):
            y = self.shift(h, offset)
            regions = [part for a in regions for part in
                       (self.choose(y, a, 0), self.choose(y, 0, a))]
            if 0 in regions:
                return 'triple'
        return 'valid'

    def check_identity(self, m):
        for r in (m.r, m.t):
            if r not in self.rules:
                self.rules[r] = self.table(3, r)
        require(self.substitute(self.rules[m.r], m.h) == self.substitute(m.h, self.rules[m.t]),
                'update identity')

    def join(self, a, b):
        require(a.t == b.r and REPS[a.r] != REPS[b.t], 'incompatible')
        k = a.k + b.k - 1
        require(k <= MAX_WIDTH, 'width limit')
        child = Map(k, a.r, b.t, self.substitute(a.h, b.h))
        return child, self.shape(child)

    def fingerprint(self, h):
        if h not in self.fingerprints:
            i, lo, hi = self.nodes[h]
            self.fingerprints[h] = sha256(b'N' + bytes([i]) + self.fingerprint(lo)
                                          + self.fingerprint(hi)).digest()
        return self.fingerprints[h]

    def statement(self, m):
        return [m.k, m.r, m.t, self.fingerprint(m.h).hex()]

    def copy(self, source, m, cache):
        def visit(h):
            if h < 2:
                return h
            if h not in cache:
                i, lo, hi = source.nodes[h]
                cache[h] = self.node(i, visit(lo), visit(hi))
            return cache[h]
        return Map(m.k, m.r, m.t, visit(m.h))

    def evaluate(self, h, x):
        while h > 1:
            i, lo, hi = self.nodes[h]
            h = hi if (x >> i) & 1 else lo
        return h
