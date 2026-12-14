"""Check archived deductions with word differentiation and an independent row reducer."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from math import gcd
from pathlib import Path

from ..integrals.audit import (canonical_field, derivative, identity, kernel, symbols, word)
from ..integrals.fields import GROUPS, monomials
from ..integrals.run import write
from .algebra import ATOMS
from .bank import HERE, OUT, digest, instance, require
from .run import evidence, read, validate


def equations(field, terms):
    table = defaultdict(dict)
    for j, w in enumerate(terms):
        for u, c in derivative(field, w).items():
            table[tuple(u.count(i) for i in range(3))][j] = c
    return dict(enumerate(table[m] for m in sorted(table)))


def combine(a, b, j):
    """Projective row equality suffices. No use of the engine's cancellation routine."""
    h = {k: a.get(k, 0)*b[j]-b.get(k, 0)*a[j] for k in a.keys() | b.keys()}
    g = gcd(*h.values())
    return {k: c//g for k, c in h.items() if c}


def step(rows, active, op, tape, counts):
    rows, active = rows.copy(), active.copy()
    by_col = defaultdict(set)
    sizes = Counter()
    for i, a in rows.items():
        sizes[len(a)] += 1
        for j in a:
            by_col[j].add(i)

    def replace(i, fresh):
        old = rows.pop(i)
        sizes[len(old)] -= 1
        for j in old.keys()-fresh.keys():
            by_col[j].remove(i)
        if fresh:
            rows[i] = fresh
            sizes[len(fresh)] += 1
            for j in fresh.keys()-old.keys():
                by_col[j].add(i)

    def minimum():
        return min((k for k in sizes if sizes[k]), default=0)

    for i, j in tape:
        counts['operations'] += 1
        a = rows[i]
        if op == 'D':
            require(i != j and a.keys() == rows[j].keys() and len(a) >= 2, 'unmatched rows')
            replace(i, combine(a, rows[j], min(a)))
            continue
        k = len(a)
        require(j in active and j in a, 'invalid pivot')
        if op == 'L':
            require(len(by_col[j]) == 1, 'not a leaf')
        elif op in ('S', 'complete'):
            require(k == minimum() and (op == 'complete' or k <= 2), 'pivot priority')
        else:
            require(k == {'Z': 1, 'R': 2, 'T': 3}[op], 'wrong row length')
        replace(i, {})
        active.remove(j)
        for r in tuple(by_col[j]):
            replace(r, combine(rows[r], a, j))
    if op == 'D':
        supports = [frozenset(a) for a in rows.values() if len(a) >= 2]
        require(len(supports) == len(set(supports)), 'missed cancellation')
    elif op == 'L':
        require(all(len(v) != 1 for v in by_col.values()), 'missed leaf')
    elif op == 'complete':
        require(not rows, 'remaining constraints')
    elif op == 'S':
        require(not sizes[1] and not sizes[2], 'missed short row')
    else:
        require(not sizes[{'Z': 1, 'R': 2, 'T': 3}[op]], 'incomplete sweep')
    return rows, active


def check(entry, tally):
    case = entry['case']
    ledger = entry['ledger']
    field = [symbols(p) for p in case['field']]
    terms = tuple(word(m) for m in monomials(case['degree']))
    dim, _ = kernel(field, terms)
    expected = entry['planted']
    require(dim == int(bool(expected)) == int(ledger['positive']), 'nullity')
    if expected:
        planted = identity(field, expected)
        require(all(w in terms for w in planted) and any(set(w) == {0, 1, 2} for w in planted),
                'degree or support')
    require(not ledger['face_only'], 'face shortcut')
    witness_cache = set()

    def answer(rec):
        tally['decisions'] += 1
        h = digest(rec['answer'])
        if h in witness_cache:
            return
        witness_cache.add(h)
        require(bool(rec['answer']) == bool(expected), 'incorrect decision')
        if expected:
            v = identity(field, rec['answer'])
            require(v.keys() == planted.keys(), 'unexpected terms')
            w = next(iter(v))
            require(all(v[x]*planted[w] == planted[x]*v[w] for x in v), 'not proportional')

    rows = equations(field, terms)
    active = set(range(len(terms)))
    require(set(ledger['full']) == {'sparse', 'peel', 'face', 'complete'}, 'controls')
    for rec in ledger['full'].values():
        answer(rec)
    step(rows, active, 'complete', ledger['full']['complete']['tapes'][0], tally)
    visited = set()

    def walk(name, matrix, live, proof):
        rec = ledger['states'][name]
        visited.add(name)
        answer(rec)
        require(rec['rows'] == len(matrix) and rec['dim'] == len(live) and
                rec['effect'] == proof, 'state binding')
        expected_ops = set(ATOMS) if len(name) < 4 and live else set()
        require(expected_ops == set(rec['steps']), 'missing branch')
        for op, (cost, tape) in rec['steps'].items():
            require(cost > 0, 'unpriced step')
            tally['sweeps'] += 1
            new, free = step(matrix, live, op, tape, tally)
            if tape:
                walk(name+op, new, free, digest([proof, op == 'D', tape]))

    walk('', rows, active, '')
    require(visited == set(ledger['states']), 'orphan evidence')
    tally['states'] += len(visited)
    return canonical_field(field)


def audit(out):
    lock = validate(out)
    data, summary, draw = evidence(out), read(out/'summary.json'), read(out/'seed.json')
    require(draw['lock'] == lock and summary['seed'] == draw and
            digest(data) == summary['evidence'], 'evidence drift')
    fields, names, tally = set(), set(), Counter()
    for group in GROUPS:
        entries = data['groups'][group]
        require(len(entries) == 40, 'panel size')
        for i, entry in enumerate(entries):
            expected = instance(draw['public'], group, i//10, i % 10, entry['attempt'])
            require(expected == (entry['case'], entry['planted']), 'case binding')
            signature = check(entry, tally)
            require(signature not in fields, 'duplicate signature')
            fields.add(signature)
            names.add(entry['case']['name'])
        print(group, dict(tally), flush=True)
    require(len(names) == len(fields) == 200, 'case count')
    return dict(summary=digest(summary), fields=len(fields), counts=dict(tally),
                source=sha256((HERE/'audit.py').read_bytes()).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    target = parser.parse_args().out
    result = audit(target)
    file = target/'audit.json'
    if file.exists():
        require(result == read(file), 'audit drift')
    else:
        write(file, result)
    print(result)
