"""Persistent algebraic operations. A result is a row, available to the same matcher."""
from collections import Counter
from copy import deepcopy
from dataclasses import dataclass
from math import gcd

from ..library import digest, require
from .checker import INPUT, SOURCE, certify, verify_use


def normalize(row):
    g = gcd(*row.values())
    if row[min(row)] < 0:
        g = -g
    return {j: v//g for j, v in row.items()}


@dataclass
class Fact:
    producer: str
    ids: tuple
    pivots: tuple
    row: dict

    def signature(self):
        return tuple(sorted(self.row.items()))


class Rulebook:
    def __init__(self):
        self.records = {SOURCE: INPUT}
        self.depths = {SOURCE: 0}
        self.dispatch = {}

    def admit(self, key, body):
        require(digest(body) == key and key not in self.records, 'changed or duplicate formula')
        certify(body, self.records)
        masks = tuple(body['masks'])
        require(masks not in self.dispatch, 'block already learned')
        self.records[key] = deepcopy(body)
        self.depths[key] = 1+max(self.depths[p] for p in body['parents'])
        self.dispatch[masks] = key

    def withdraw(self, key):
        require(key in self.records and key != SOURCE, 'unknown formula')
        removed = []
        for k, b in list(self.records.items()):
            if k == key or any(p not in self.records for p in b['parents']):
                removed.append(k)
                del self.records[k], self.depths[k], self.dispatch[tuple(b['masks'])]
        return removed

    def export(self):
        return deepcopy([[k, b] for k, b in self.records.items() if k != SOURCE])

    @classmethod
    def load(cls, payload):
        lib = cls()
        for key, body in payload:
            lib.admit(key, body)
        return lib


def apply(body, matrix, ids, pivots, work):
    """Evaluate the learned polynomials on a concrete block. Return a checked consequence."""
    require(len(set(ids)) == len(ids) == len(body['weights']) and
            len(set(pivots)) == len(pivots) == len(ids)-1, 'malformed binding')
    rows = [matrix[i] for i in ids]
    for col, p in enumerate(pivots):
        work['guards'] += len(rows)
        if sum(1 << i for i, r in enumerate(rows) if r.get(p)) != body['masks'][col]:
            return None
    coeff = []
    total = Counter()
    for i, polynomial in enumerate(body['weights']):
        c = 0
        for term in polynomial:
            v = term[0]
            for j, k in enumerate(term[1:]):
                v *= rows[k][pivots[j]]
                work['formula'] += 1
            c += v
        if not c:
            return None  # an accidental specialization would use fewer premises
        coeff.append(c)
        for k, v in rows[i].items():
            total[k] += c*v
            work['combine'] += 1
    out = {j: a for j, a in total.items() if a}
    if not out:
        return None
    verify_use(body, rows, pivots, coeff, out)
    work['verification'] += (sum(map(len, rows)) + sum(map(len, body['weights']))*len(pivots)
                             + len(ids)*len(pivots)+len(out))
    return normalize(out), coeff
