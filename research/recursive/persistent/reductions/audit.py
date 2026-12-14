"""Independent post-run identification of the formulas and audit of the applied rules."""
from collections import Counter, defaultdict
from itertools import permutations
from math import gcd
from hashlib import sha256
import gzip
import json

from ...deductions.audit import equations, step, symbols, word, identity, kernel
from ...integrals.fields import monomials
from ..library import digest, require
from .checker import INPUT, SOURCE
from .solver import prepare
from .study import OUT, HERE, read, write


def signed_minors(masks):
    """Independent construction by the alternating determinant expansion."""
    n = len(masks)+1
    out = [dict() for _ in range(n)]
    for perm in permutations(range(n)):
        if all(mask & (1 << i) for mask, i in zip(masks, perm[1:])):
            inversions = sum(x > y for j, x in enumerate(perm) for y in perm[j+1:])
            out[perm[0]][perm[1:]] = (-1)**inversions
    return out


def identify(body):
    expected = signed_minors(body['masks'])
    actual = [{tuple(t[1:]): t[0] for t in p} for p in body['weights']]
    require(all(map(bool, actual)) and
            all(len(p) == len(t) for p, t in zip(actual, body['weights'], strict=True)),
            'empty or repeated product')
    if actual == expected:
        return 1
    require(actual == [{k: -v for k, v in row.items()} for row in expected], 'not signed minors')
    return -1


def determinant(a):
    """Expansion by first row, for small concrete blocks."""
    if not a:
        return 1
    return sum((-1)**j * c * determinant([r[:j]+r[j+1:] for r in a[1:]])
               for j, c in enumerate(a[0]) if c)


def normal(a):
    h = gcd(*a.values())
    if a[min(a)] < 0:
        h = -h
    return {j: v//h for j, v in a.items()}


def check_trace(trace, raw, known, origins):
    """Prove the exact row directly from original premises, without invoking the matcher."""
    ids, pivots = trace['ids'], trace['pivots']
    n = len(ids)
    require(len(set(ids)) == n and len(set(pivots)) == len(pivots) == n-1, 'shape')
    rows = [raw[i] for i in ids]
    matrix = [[r.get(p, 0) for p in pivots] for r in rows]
    coeff = [(-1)**i*determinant(matrix[:i]+matrix[i+1:]) for i in range(n)]
    if trace['key'] != 'direct':
        body, sign = known[trace['key']]
        require(body['masks'] == [sum(1 << i for i, row in enumerate(matrix) if row[j])
                                  for j in range(n-1)], 'guard')
        require(trace['weights'] == [sign*v for v in coeff] and all(coeff), 'weight mismatch')
        x, y = trace['inputs']
        require(set(x) | set(y) == set(ids) and
                any(sorted([p, q]) == body['parents']
                    for p in origins[tuple(x)] for q in origins[tuple(y)]), 'missing parents')
    total = Counter()
    for c, row in zip(coeff, rows):
        for j, w in row.items():
            total[j] += c*w
    out = {j: v for j, v in total.items() if v}
    require(out and not out.keys() & set(pivots) and
            sorted(normal(out).items()) == [tuple(p) for p in trace['result']], 'wrong row')
    origins[tuple(ids)].add(trace['key'])
    return dict(trace['result'])


def audit(out=OUT):
    summary = read(out/'summary.json')
    payload = read(out/'operations.json')
    book = {SOURCE: (INPUT, 1)}
    for k, body in payload['operations']:
        require(k == digest(body) and all(p in book for p in body['parents']), 'formula binding')
        book[k] = body, identify(body)
    with gzip.open(out/'proofs.json.gz') as stream:
        evidence = json.load(stream)
    with gzip.open(out/'histories.json.gz') as stream:
        histories = json.load(stream)
    require(digest(evidence) == summary['evidence'] and digest(histories) == summary['histories']
            and digest(payload) == summary['operations'], 'evidence drift')
    arms = {}
    for label, history in histories.items():
        known = {SOURCE: (INPUT, 1)}
        for event in history:
            for admission in event['admitted']:
                key, body = admission['key'], admission['body']
                require(key == digest(body) and all(p in known for p in body['parents']), 'history')
                if key != event.get('withdrawn'):
                    known[key] = body, identify(body)
            if event['generation'] == 1 and label == 'learned':
                arms['first'] = known.copy()
        arms[label] = known
    require(arms['learned'] == book, 'export drift')
    tally, uses, per_size = Counter(), Counter(), Counter()
    for item in evidence:
        case = item['entry']['case']
        field = [symbols(p) for p in case['field']]
        terms = tuple(word(m) for m in monomials(case['degree']))
        dim, _ = kernel(field, terms)
        raw = equations(field, terms)
        baseline = item['runs']['none']['initial']
        residual, live = step(raw, set(range(len(terms))), 'S', baseline, tally)
        # The independent reducer only preserves rows up to scaling. Each
        # cofactor scales with the product of all row scales except its own.
        # Verify the actual representatives before checking the integer multipliers.
        node, initial = prepare(case)
        require(initial == baseline and node.rows.keys() == residual.keys() and
                all(normal(node.rows[i]) == normal(row) for i, row in residual.items()),
                'nonproportional premise')
        residual = node.rows
        for label, run in item['runs'].items():
            require(run['initial'] == baseline and run['before'] == len(live), 'initial closure')
            tally['decisions'] += 1
            require(bool(run['answer']) == bool(dim), 'disagreement')
            if run['answer']:
                require(dim == 1 and all(w in terms for w in identity(field, run['answer'])),
                        'invalid witness')
            origins, expanded = defaultdict(set), residual.copy()
            for i in residual:
                origins[(i,)].add(SOURCE)
            index = max(residual, default=-1)+1
            for trace in run['trace']:
                require((label == 'direct') == (trace['key'] == 'direct'), 'wrong proof kind')
                row = check_trace(trace, residual, arms.get(label, {}), origins)
                if label == 'learned':
                    uses[trace['key']] += 1
                    per_size[str(len(trace['ids']))] += 1
                if len(row) <= 2:
                    expanded[index] = row
                    index += 1
            _, left = step(expanded, live, 'S', run['extra'], tally)
            require(run['after'] == len(left), 'residual dimension')
    require(dict(uses) == summary['results']['uses'], 'firing counts')
    return dict(summary=digest(summary), operations=len(book)-1, uses=dict(uses),
                sizes=dict(per_size), counts=dict(tally),
                source=sha256((HERE/'audit.py').read_bytes()).hexdigest())


if __name__ == '__main__':
    result = audit()
    file = OUT/'audit.json'
    if file.exists():
        require(read(file) == result, 'post-run audit drift')
    else:
        write(file, result)
    print({k: v for k, v in result.items() if k != 'uses'})
