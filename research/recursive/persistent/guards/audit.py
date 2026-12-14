"""Independent integer certificates for row dependencies and replacement programs."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from pathlib import Path

from ..library import digest, require
from ..reductions.study import read, write
from ..scheduling.audit import matrix, plan, verify_attempt
from ...deductions.audit import combine, step
from ...integrals.audit import identity
from .study import OUT, design, stream


def inspect(t, parent, table, counters, remedies):
    """Replay the exact prefix at every claim, independent of rational substitutions."""
    selected = [tuple(e) for e, _ in parent['steps']]
    tape = t['steps']
    extra = {tuple(e) for e, _ in tape} - set(selected)
    rows = {e: table.get(e, {}) for e in [*selected, *extra]}
    columns = set()
    zeros = defaultdict(list)
    probes = defaultdict(list)
    for z in t['zeros']:
        require(0 <= z['at'] <= len(tape) and 0 <= z['row'] < len(selected), 'invalid zero')
        zeros[z['at']].append(z)
    for p in t['probes']:
        require(0 <= p['at'] < len(selected) and p['at'] <= len(tape), 'probe index')
        probes[p['at']].append(p)
    removed, used = set(), set()
    for i in range(len(tape)+1):
        for z in zeros[i]:
            e = selected[z['row']]
            require(e in rows and not rows[e], 'equation did not vanish')
            del rows[e]
            removed.add(z['row'])
            counters['dependencies'] += 1
            counters['early'] += int(z['early'])
        for p in probes[i]:
            b = remedies[p['key']]
            e = tuple(b['equation'])
            require(b['plan'] == t['key'] and p['row'] == b['position'] and p['row'] in removed,
                    'wrong remedy')
            if p['used']:
                require(i < len(tape) and tuple(tape[i][0]) == e and e in extra and rows[e],
                        'invalid remedy use')
                counters['reused'] += 1
                used.add(e)
            else:
                # Recompute that specific candidate even when it is outside the tape.
                v = table.get(e, {})
                pivots = []
                for label, col in tape[:i]:
                    a = table[tuple(label)]
                    for previous, j in pivots:
                        if j in a:
                            a = combine(a, previous, j)
                    pivots.append((a, col))
                    if col in v:
                        v = combine(v, a, col)
                require(not v, 'incorrectly dismissed replacement')
                counters['redundant'] += 1
        if i == len(tape):
            break
        label, j = tape[i]
        e = tuple(label)
        require(e in rows and j not in columns and rows[e].get(j), 'unsupported pivot')
        if e in extra:
            require(set(rows) <= extra and removed, 'premature replacement')
            counters['replacement_pivots'] += 1
        pivot = rows.pop(e)
        columns.add(j)
        for k, row in rows.items():
            if j in row:
                rows[k] = combine(row, pivot, j)
    counters['pivots'] += len(columns)
    require(t['pivots'] == len(tape) <= len(selected), 'length')
    if t['answer'] is not None:
        require((t['answer'] and t['outcome'] == 'witness') or
                (t['answer'] == [] and len(columns) == len(selected) and
                 t['outcome'] == 'full_rank'), 'bad conclusion')
    else:
        require(t['outcome'] == 'cut' or (t['outcome'] == 'dependent' and removed), 'no proof')
    if t['successor']:
        require(t['successor'] == plan(parent['degree'], tape) and
                len(columns) == len(selected) and t['answer'] is not None, 'unproved successor')
    for item in t['remedies']:
        b = item['body']
        require(b['plan'] == t['key'] and b['position'] in removed
                and tuple(b['equation']) in extra-used, 'remedy without new independent row')


@lru_cache(1024)
def cold(raw, degree, tape):
    _, terms, bound, table = matrix(raw, degree)
    labels = sorted(table)
    step({i: table[e] for i, e in enumerate(labels)}, set(range(len(terms))), 'complete',
         tape, Counter())
    require(len(tape) == len(terms)-bound, 'incorrect full rank')
    return plan(degree, [[list(labels[i]), j] for i, j in tape[:len(terms)-1]])


def run_checks(entries, records, counters):
    catalog, watches, remedies = {}, {}, {}
    last, patches = {}, {}
    chains = {}
    best = []
    for i, (e, r) in enumerate(zip(entries, records, strict=True), 1):
        case = e['case']
        degree = case['degree']
        raw = tuple(tuple(map(tuple, f)) for f in case['field'])
        field, terms, bound, table = matrix(raw, degree)
        require(bound == int(bool(e['witness'])) == int(bool(r['answer'])), 'decision')
        if r['answer']:
            require(identity(field, r['answer']).keys() <= set(terms), 'identity')
        counters['decisions'] += 1
        require(sum(r['charges'].values()) == r['work'], 'bill')
        t = r['attempt']
        if t:
            require(sum(t['charges'].values()) == t['work'] == r['charges']['attempt'],
                    'attempt bill')
            parent = catalog[t['key']]
            require(degree == parent['degree'], 'degree')
            if 'steps' in t:
                inspect(t, parent, table, counters, remedies)
                require(t['guard'] == last.get(degree), 'stale watch')
                watched = watches[t['guard']]['positions'] if t['guard'] else []
                if t['guard']:
                    require(all(not z['early'] or z['row'] in watched for z in t['zeros']),
                            'unexpected monitoring')
                for a in t['admissions']:
                    b = a['body']
                    pos = b['added']
                    require(digest(b) == a['key'] and b['type'] == 'dependent-row-watch-v1'
                            and b['degree'] == degree and pos not in watched and
                            b['parent'] == last.get(degree) and b['positions'] == sorted(watched+[pos])
                            and any(z['row'] == pos for z in t['zeros']), 'guard derivation')
                    if not a['withdrawn']:
                        last[degree] = a['key']
                        watches[a['key']] = b
                        watched = b['positions']
                        counters['guards'] += 1
                for a in t['remedies']:
                    b = a['body']
                    ref = b['plan'], b['position']
                    require(b['type'] == 'replace-dependent-row-v1' and digest(b) == a['key']
                            and b['parent'] == patches.get(ref), 'remedy ancestry')
                    if not a['withdrawn']:
                        remedies[a['key']] = b
                        patches[ref] = a['key']
                        counters['remedies'] += 1
            else:
                verify_attempt(t, parent, table, counters)
            if t['answer'] is not None:
                require(t['answer'] == r['answer'] and not r['tape'], 'attempt answer drift')
                best = max(best, chains[t['key']]+[i], key=len)
        if r['tape']:
            body = cold(raw, degree, tuple(map(tuple, r['tape'])))
            chain = [i]
            counters['full_solves'] += 1
        elif r['saved']:
            body = t['successor']
            chain = chains[t['key']]+[i]
        if r['saved']:
            key = digest(body)
            require(key == r['proposal'], 'modified plan')
            if r['saved'] == 'saved':
                catalog[key], chains[key] = body, chain
                if len(catalog) > 48:
                    del catalog[next(iter(catalog))]
            elif r['saved'] == 'retained':
                require(catalog[key] == body, 'not a duplicate')
            else:
                require(r['saved'] == 'withdrawn', 'bad registration')
    return best


def audit(out):
    lock = read(out/'lock.json')
    report = read(out/'summary.json')
    draw = read(out/'seed.json')
    data = json.loads(gzip.decompress((out/'proofs.json.gz').read_bytes()))
    require(lock == design() and digest(lock) == draw['lock'] and draw == report['draw'] and
            digest(read(out/'preflight.json')) == draw['screen'] and digest(data) == report['evidence']
            and digest(read(out/'catalog.json')) == report['catalog'], 'archive drift')
    totals, longest = Counter(), {}
    for order, batch in data.items():
        entries = batch['entries']
        require(entries == stream(draw['public'], order), 'field drift')
        longest[order] = {}
        for method, rows in batch['runs'].items():
            longest[order][method] = run_checks(entries, rows, totals)
            require(sum(r['work'] for r in rows) == report['metrics'][order][method]['work'],
                    'cost totals')
    return dict(totals=dict(totals), longest=longest, report=digest(report),
                source=sha256(Path(__file__).read_bytes()).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    out = parser.parse_args().out
    result = audit(out)
    path = out/'audit.json'
    if path.exists():
        require(result == read(path), 'audit changed')
    else:
        write(path, result)
    print(result['totals'])
