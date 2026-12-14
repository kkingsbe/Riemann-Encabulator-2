"""Post-run diagnostics of conditional replacement cost and the longest plan chain."""
import argparse
from collections import Counter
from fractions import Fraction
import gzip
from hashlib import sha256
import json
from pathlib import Path

from ..library import digest, require
from ..reductions.study import read, write
from ..scheduling.audit import matrix
from ...deductions.audit import combine
from ...integrals.audit import derivative
from .audit import run_checks
from .study import MAIN, OUT, compare, tally


def lift_cost(case, t):
    """Reprice each full derivative in a one-replacement receipt independently."""
    field, terms, _, table = matrix(tuple(tuple(map(tuple, f)) for f in case['field']),
                                    case['degree'])
    tape = t['steps']
    require(len(tape) == len(terms)-1 and len(t['zeros']) == 1, 'expected one replacement')
    rows = {tuple(e): table[tuple(e)] for e, _ in tape}
    saved = []
    costs = []
    for e, j in tape:
        pivot = rows.pop(tuple(e))
        saved.append((pivot, j))
        for k, row in rows.items():
            if j in row:
                rows[k] = combine(row, pivot, j)
        if len(rows) > 1:
            continue
        free = min(set(range(len(terms)))-{k for _, k in saved})
        x = {free: Fraction(1)}
        for row, col in reversed(saved):
            x[col] = -sum((v*x.get(l, 0) for l, v in row.items() if l != col), Fraction())/row[col]
        live = [l for l, v in x.items() if v]
        lift = len(terms)+3*len(live)+sum(len(row) for row, _ in saved)
        verify, residual = 0, Counter()
        for l in live:
            w = terms[l]
            diff = derivative(field, w)
            verify += sum(len(field[i]) for i in set(w))+len(diff)
            for label, v in diff.items():
                residual[label] += x[l]*v
        select = sum(bool(v) for v in residual.values()) if rows else 0
        costs.append(dict(lift=lift, verify=verify, select=select))
    for k in costs[0]:
        require(sum(c[k] for c in costs) == t['charges'][k], 'derivative price drift')
    return sum(costs[0].values())


def envelope(data):
    base = data['runs']['fixed_once']
    actual = data['runs'][MAIN]
    count = Counter()
    for e, r, other in zip(data['entries'], base, actual, strict=True):
        count['work'] += r['work']
        count['net'] += r['work']-other['work']
        t = r['attempt']
        if t and t['zeros']:
            q = other['attempt']
            require(t['steps'] == q['steps'] and t['zeros'] == q['zeros'], 'changed pivots')
            price = lift_cost(e['case'], t)
            count['opportunities'] += 1
            count['free_choice'] += price
            if q['probes']:
                require(len(q['probes']) == 1 and q['probes'][0]['used'], 'missed remedy')
                count['avoided'] += price
                count['selection'] += q['charges']['select']
            count['storage'] += q['charges'].get('synthesis', 0)
            count['lookup'] += q['charges']['remedy_lookup']
        else:
            require(r['work'] == other['work'], 'unrelated change')
    require(count['net'] == count['avoided']-count['selection']-count['storage']-count['lookup'],
            'unexplained delta')
    return dict(count)


def cascade(data, chain):
    method = 'combined'
    original = data['runs'][method]
    entries = data['entries']
    base = tally(entries, original)
    totals, effects = Counter(), []
    keys = [original[i-1]['proposal'] for i in chain[:-1]]
    for i, key in zip(chain[:-1], keys):
        alt = compare(method, entries, ['plan', i, key])
        require(original[:i-1] == alt[:i-1] and alt[i-1]['saved'] == 'withdrawn' and
                alt[i-1]['work'] == original[i-1]['work'], 'withdrawal mismatch')
        score = tally(entries, alt)
        run_checks(entries, alt, totals)
        effects.append(dict(event=i, key=key, trace=digest(alt), solves=score['solves'],
                            delta=score['work']-base['work'],
                            last_delta=alt[chain[-1]-1]['work']-original[chain[-1]-1]['work'],
                            recovered=any(r['proposal'] == key and r['saved'] == 'saved'
                                          for r in alt[i:])))
    require(compare(method, entries) == original, 'restore mismatch')
    same = all(data['runs']['prior'][i-1]['proposal'] == k for i, k in zip(chain[:-1], keys))
    return dict(chain=chain, prior_same_plans=same, withdrawals=effects, checks=dict(totals),
                original=digest(original))


def analyze(out):
    data = json.loads(gzip.decompress((out/'proofs.json.gz').read_bytes()))
    report, audit = read(out/'summary.json'), read(out/'audit.json')
    require(digest(data) == report['evidence'] and digest(report) == audit['report'], 'drift')
    return dict(bills={k: envelope(v) for k, v in data.items()},
                cascade=cascade(data['mixed'], audit['longest']['mixed']['combined']),
                evidence=digest(data), source=sha256(Path(__file__).read_bytes()).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    out = parser.parse_args().out
    result = analyze(out)
    path = out/'bounds.json'
    if path.exists():
        require(result == read(path), 'post-run drift')
    else:
        write(path, result)
    print(result['bills'], result['cascade']['prior_same_plans'])
    for r in result['cascade']['withdrawals']:
        print(r['event'], r['last_delta'], r['delta'], r['solves'], r['recovered'])
