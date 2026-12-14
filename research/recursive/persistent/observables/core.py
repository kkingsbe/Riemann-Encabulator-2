"""Sparse integer polynomials. Every coordinate space has the same term language."""
from collections import Counter
from math import gcd

from ..library import require


class Exhausted(Exception):
    """A deterministic work limit, independent of machine speed."""


class Meter:
    def __init__(self, limit):
        self.limit = limit
        self.work = 0
        self.partial = Counter()
        self.phase = 'read'

    def pay(self, units):
        room = self.limit-self.work
        self.work += min(room, units)
        self.partial[self.phase] += min(room, units)
        if room < units:
            raise Exhausted()


def term(i):
    return {(i,): 1}


def pack(p):
    return [[list(m), c] for m, c in sorted(p.items()) if c]


def unpack(doc):
    return {tuple(m): c for m, c in doc}


def degree(p):
    return max(map(len, p), default=0)


def add(a, b, scale=1):
    out = dict(a)
    for m, c in b.items():
        v = out.get(m, 0)+scale*c
        if v:
            out[m] = v
        else:
            out.pop(m, None)
    return out


def mul(a, b, meter):
    meter.pay(len(a)*len(b))
    out = {}
    for u, i in a.items():
        for v, j in b.items():
            key = tuple(sorted(u+v))
            out[key] = out.get(key, 0)+i*j
    return {m: c for m, c in out.items() if c}


def monomials(weights, limit):
    """Enumerate each nonconstant monomial once, in weighted degree order."""
    def visit(remaining, first, prefix):
        for j in range(first, len(weights)):
            if weights[j] == remaining:
                yield prefix+(j,)
            elif weights[j] < remaining:
                yield from visit(remaining-weights[j], j, prefix+(j,))
    for target in range(1, limit+1):
        yield from visit(target, 0, ())


def evaluate(p, images, meter):
    out = Counter()
    for m, c in p.items():
        piece = {(): c}
        for i in m:
            piece = mul(piece, images[i], meter)
        meter.pay(len(piece))
        out.update(piece)
    return {m: c for m, c in out.items() if c}


def action(kind, images, p, meter):
    if kind == 'map':
        return evaluate(p, images, meter)
    require(kind == 'flow', 'unknown operation')
    out = Counter()
    for m, c in p.items():
        for pos, i in enumerate(m):
            rest = m[:pos]+m[pos+1:]
            meter.pay(len(images[i]))
            for v, coeff in images[i].items():
                out[tuple(sorted(rest+v))] += c*coeff
    return {m: c for m, c in out.items() if c}


def pivot(p):
    return max(p, key=lambda m: (len(m), m))


def primitive(p):
    if not p:
        return {}
    d = gcd(*p.values())*(1 if p[pivot(p)] > 0 else -1)
    return {m: c//d for m, c in p.items()}


class Span:
    """Fraction-free elimination. Keep a polynomial recording the column operations."""
    def __init__(self, meter):
        self.rows = {}
        self.meter = meter

    def reduce(self, p, recipe, *, complete=False):
        while p:
            self.meter.pay(len(p))
            keys = p.keys() & self.rows.keys() if complete else p
            if not keys:
                break
            lead = pivot(keys)
            if lead not in self.rows:
                break
            q, formula = self.rows[lead]
            self.meter.pay(2*(len(p)+len(q)+len(recipe)+len(formula)))
            d = gcd(p[lead], q[lead])
            x, y = q[lead]//d, -p[lead]//d
            p = add({m: c*x for m, c in p.items()}, q, y)
            recipe = add({m: c*x for m, c in recipe.items()}, formula, y)
            common = gcd(*p.values(), *recipe.values())
            if common > 1:
                p = {m: c//common for m, c in p.items()}
                recipe = {m: c//common for m, c in recipe.items()}
        return p, recipe

    def append(self, p, recipe):
        p, recipe = self.reduce(p, recipe)
        if not p:
            return primitive(recipe)
        self.rows[pivot(p)] = (p, recipe)
        return None


class Coordinates:
    """Infer polynomial expressions in earlier observations by span membership."""
    def __init__(self, features, meter):
        self.features = features
        self.weights = [degree(p) for p in features]
        self.span = Span(meter)
        self.span.append({(): 1}, {(): 1})
        self.cache = {(): {(): 1}}
        self.depth = 0

    def express(self, target):
        marker = (-1,)
        residue, coeffs = self.span.reduce(target, {marker: 1}, complete=True)
        # A new column may also cancel the previous unreduced leading monomial.
        if residue and self.depth < degree(target):
            for m in monomials(self.weights, degree(target)):
                if m in self.cache:
                    continue
                value = mul(self.cache[m[:-1]], self.features[m[-1]], self.span.meter)
                self.cache[m] = value
                self.span.append(value, {m: 1})
            self.depth = degree(target)
            residue, coeffs = self.span.reduce(residue, coeffs, complete=True)
        if residue:
            return None, primitive(residue)
        scale = coeffs.pop(marker)
        if any(v % scale for v in coeffs.values()):
            return None, {}
        return {m: -v//scale for m, v in coeffs.items()}, {}


def system(arity, actions):
    return dict(arity=arity, actions=[[kind, [pack(p) for p in entries]]
                                      for kind, entries in actions])


def operators(doc):
    return [(kind, [unpack(p) for p in entries]) for kind, entries in doc['actions']]
