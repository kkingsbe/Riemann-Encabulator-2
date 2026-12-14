"""Compile a checked two-row identity into sparse rational substitutions."""
from collections import Counter
from fractions import Fraction
from heapq import heappop, heappush
from math import lcm

from ..library import digest, require
from ..reductions.checker import SOURCE, certify
from ...deductions.algebra import System
from ...integrals.solver import columns, inputs


def compile_pair(book):
    """Divide the identity by the target multiplier, then share the pivot ratios.

    Accept both signs of the same identity. The bound column is nonzero in
    both operands. No other archived program is silently substituted.
    """
    key = book.dispatch.get((3,))
    require(key is not None, 'missing cancellation premise')
    body = book.records[key]
    require(key == digest(body) and body['parents'] == [SOURCE, SOURCE], 'corrupt premise')
    certify(body, book.records)
    a, b = body['weights']
    require(len(a) == len(b) == 1 and a[0][1:] == [1] and b[0][1:] == [0]
            and b[0][0] == -a[0][0], 'unsupported lowering')
    return b[0][0] * a[0][0]


def scaled(x, y):
    """Represent exact quotients cheaply when they are integral."""
    if type(x) is int and type(y) is int:
        q, r = divmod(x, y)
        return Fraction(x, y) if r else q
    return x/y


def clear_denominators(node, charges):
    for i, row in node.rows.items():
        scale = lcm(*(v.denominator for v in row.values()))
        node.rows[i] = {k: int(v*scale) for k, v in row.items()}
        charges['conversion'] += 2*len(row)


def eliminate(root, plan, *, coefficient=-1):
    """Shortest eligible row, then an ordering and an incidence-based pivot.

    Each row update touches only pivot coordinates. 'direct' callers can
    supply the mathematical factor -1 without a learned premise.
    """
    require(coefficient == -1, 'invalid substitution')
    width, order, column = plan
    require(width in (2, 100) and order in ('low', 'high', 'fresh')
            and column in ('rare', 'common', 'left', 'right'), 'unknown plan')
    s = root.clone()
    heap, tape, charges = [], [], Counter()
    stamps = {}
    seq = 0

    def enqueue(i):
        nonlocal seq
        size = len(s.rows[i])
        if size <= width:
            seq += 1
            stamps[i] = seq
            priority = i if order == 'low' else -i if order == 'high' else -seq
            heappush(heap, (size, priority, i, seq))

    charges['queue'] += len(s.rows)
    for i in sorted(s.rows):
        enqueue(i)
    while heap and s.rows:
        size, _, i, serial = heappop(heap)
        charges['queue'] += 1
        if i not in s.rows or stamps[i] != serial:
            continue
        pivot = s.rows.pop(i)
        if column == 'rare':
            j = min(pivot, key=lambda k: (len(s.cols[k]), k))
        elif column == 'common':
            j = min(pivot, key=lambda k: (-len(s.cols[k]), k))
        else:
            j = (min if column == 'left' else max)(pivot)
        tape.append([i, j])
        s.lift.append((j, pivot))
        charges['pivot'] += 2*size
        for k in pivot:
            s.cols[k].remove(i)
        targets = s.cols.pop(j)
        # The divisor is nonzero. A target not containing j needs no work.
        ratios = [(k, scaled(coefficient*v, pivot[j])) for k, v in pivot.items()
                  if k != j and targets]
        charges['ratios'] += len(ratios)
        for r in sorted(targets):
            row = s.rows[r].copy()
            t = row.pop(j)
            charges['delete'] += 1
            for k, ratio in ratios:
                v = row.get(k, 0) + ratio*t
                charges['updates'] += 3  # shared factor, target read, target write
                if v:
                    if k not in row:
                        s.cols[k].add(r)
                        charges['incidence'] += 1
                    row[k] = v
                else:
                    del row[k]
                    s.cols[k].remove(r)
                    charges['incidence'] += 1
            if row:
                s.rows[r] = row
                enqueue(r)
            else:
                del s.rows[r]
    if s.rows:
        clear_denominators(s, charges)
    answer, bill = s.finish()
    charges['finish'] = bill
    charges['setup'] = s.cost
    return dict(answer=answer, work=sum(charges.values()), charges=dict(charges), tape=tape)


def prepare(case):
    """Retain the original row labels during the regular derivative build."""
    node = object.__new__(System)
    node.field, node.terms = inputs(case)
    matrix, setup = columns(node.field, node.terms)
    labels = sorted(set().union(*matrix))
    index = {e: i for i, e in enumerate(labels)}
    node.rows = {i: {} for i in range(len(labels))}
    node.cols = {}
    node.lift = []
    for j, col in enumerate(matrix):
        node.cols[j] = {index[e] for e in col}
        for e, v in col.items():
            node.rows[index[e]][j] = v
    node.cost = len(node.terms)+setup+sum(map(len, matrix))
    return node, labels
