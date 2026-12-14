"""Check archived pivot sequences by independent differentiation and integer row operations."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from pathlib import Path

from ..library import digest, require
from ..reductions.study import read, write
from ...deductions.audit import combine, step
from ...integrals.audit import derivative, identity, kernel, symbols, word
from ...integrals.fields import monomials
from .study import OUT, design, stream


@lru_cache(256)
def matrix(raw, degree):
    field = [symbols(component) for component in raw]
    basis = [word(t) for t in monomials(degree)]
    bound, _ = kernel(field, basis)
    table = defaultdict(dict)
    for j, w in enumerate(basis):
        for u, a in derivative(field, w).items():
            table[tuple(u.count(i) for i in range(3))][j] = a
    return field, basis, bound, dict(table)


def plan(degree, steps):
    return dict(type='rank-witness-v1', degree=degree, steps=steps)


def verify_attempt(t, body, table, count):
    """Use unnormalized integer rows, even for failed partial attempts."""
    rows = [table.get(tuple(e), {}) for e, _ in body['steps']]
    order = list(range(len(rows)))
    columns = [j for _, j in body['steps']]
    edits = {i: (r, j) for i, r, j in t['edits']}
    require(len(edits) == len(t['edits']) and all(0 <= p <= t['pivots'] for p in edits),
            'malformed repair')
    for i in range(len(order)):
        if i in edits:
            r, j = edits[i]
            require(not rows[order[i]].get(columns[i]) and r in order[i:] and rows[r].get(j),
                    'unjustified repair')
            other = order.index(r)
            order[i], order[other] = r, order[i]
            if j in columns[i:]:
                k = columns.index(j)
                columns[k] = columns[i]
            columns[i] = j
        a, j = rows[order[i]], columns[i]
        if i == t['pivots']:
            require(t['answer'] is None and t['successor'] is None and
                    (t['outcome'] == 'cut' or (t['outcome'] == 'missing' and j not in a)),
                    'unexplained fallback')
            return
        require(j in a and j not in columns[:i], 'singular pivot')
        count['selected_pivots'] += 1
        for k in order[i+1:]:
            if j in rows[k]:
                rows[k] = combine(rows[k], a, j)
    require(t['pivots'] == len(rows) and t['answer'] is not None and
            t['outcome'] == ('witness' if t['answer'] else 'full_rank'), 'rank claim')
    expected = plan(body['degree'], [[body['steps'][r][0], j] for r, j in zip(order, columns)])
    require(t['successor'] == (expected if edits else None), 'wrong repair product')
    count['complete_plans'] += 1


def audit_run(entries, receipts, tally):
    catalog, ancestry = {}, {}
    links = []
    for i, (e, r) in enumerate(zip(entries, receipts, strict=True), 1):
        case = e['case']
        field, terms, bound, table = matrix(tuple(tuple(map(tuple, f)) for f in case['field']),
                                            case['degree'])
        require(int(bool(e['witness'])) == bound == int(bool(r['answer'])), 'bad decision')
        if r['answer']:
            require(identity(field, r['answer']).keys() <= set(terms), 'witness out of basis')
        tally['decisions'] += 1
        if 'charges' not in r:
            require('strategy' in r, 'missing price')
            continue
        require(r['work'] == sum(r['charges'].values()), 'wrong bill')
        t = r['attempt']
        if t:
            require(t['work'] == sum(t['charges'].values()) == r['charges']['attempt'],
                    'attempt price')
            body = catalog[t['key']]
            require(body['degree'] == case['degree'], 'wrong degree')
            verify_attempt(t, body, table, tally)
            if t['answer'] is not None:
                require(t['answer'] == r['answer'] and not r['tape'], 'mismatched result')
                links.append(ancestry[t['key']]+[i])
        if r['tape']:
            labels = sorted(table)
            rows = {k: table[u] for k, u in enumerate(labels)}
            step(rows, set(range(len(terms))), 'complete', r['tape'], tally)
            require(len(r['tape']) == len(terms)-bound, 'cold rank')
        if r.get('saved'):
            if r['tape']:
                needed = r['tape'][:len(terms)-1]
                new = plan(case['degree'], [[list(labels[k]), j] for k, j in needed])
                chain = [i]
            else:
                new = t['successor']
                chain = ancestry[t['key']]+[i]
            key = digest(new)
            require(new and key == r['proposal'], 'wrong program digest')
            if r['saved'] == 'saved':
                catalog[key], ancestry[key] = new, chain
                tally['saved'] += 1
            elif r['saved'] == 'retained':
                require(catalog[key] == new, 'false duplicate')
            else:
                require(r['saved'] == 'withdrawn', 'unknown change')
    return max(links, key=len, default=[])


def audit(out):
    report = read(out/'summary.json')
    lock = read(out/'lock.json')
    draw = read(out/'seed.json')
    require(design() == lock and draw == report['draw'] and draw['lock'] == digest(lock)
            and draw['screen'] == digest(read(out/'preflight.json')), 'design drift')
    data = json.loads(gzip.decompress((out/'proofs.json.gz').read_bytes()))
    require(digest(data) == report['evidence'] and
            digest(read(out/'catalog.json')) == report['catalog'], 'evidence drift')
    totals, chains = Counter(), {}
    for order, batch in data.items():
        entries = batch['entries']
        require(entries == stream(draw['public'], order), 'changed fields or order')
        chains[order] = {}
        for arm, records in batch['runs'].items():
            chains[order][arm] = audit_run(entries, records, totals)
            require(sum(r['work'] for r in records) == report['metrics'][order][arm]['work'],
                    'cost drift')
    return dict(totals=dict(totals), longest=chains, report=digest(report),
                source=sha256(Path(__file__).read_bytes()).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    out = parser.parse_args().out
    result = audit(out)
    path = out/'audit.json'
    if path.exists():
        require(result == read(path), 'audit mismatch')
    else:
        write(path, result)
    print(result)
