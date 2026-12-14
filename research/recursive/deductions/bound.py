"""Post-pilot checks. Contract zero/ratio components and optimize arbitrary tactical depth."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

from ..integrals.audit import symbols, word
from ..integrals.run import write
from .algebra import ATOMS, System
from .audit import equations
from .bank import HERE, OUT, digest, require
from .gate import training
from .language import build
from .ledger import inputs
from .run import evidence, read, validate


def restrict(rows, projection):
    result = []
    for row in rows:
        a = defaultdict(Fraction)
        for j, c in row.items():
            if projection[j] is not None:
                k, w = projection[j]
                a[k] += c*w
        if any(a.values()):
            result.append({k: c for k, c in a.items() if c})
    return result


def contract(rows, n):
    """Simultaneously propagate all forced zeros and ratios, with no pivot queue."""
    projection = [(j, Fraction(1)) for j in range(n)]
    waves, contradictions = 0, 0
    while True:
        residual = restrict(rows, projection)
        forced, edges = set(), defaultdict(list)
        for a in residual:
            if len(a) == 1:
                forced.update(a)
            elif len(a) == 2:
                (j, c), (k, d) = a.items()
                edges[j].append((k, -c/d))
                edges[k].append((j, -d/c))
        roots = sorted({v[0] for v in projection if v is not None})
        if not (forced or edges):
            return projection, residual, dict(waves=waves, contradictions=contradictions,
                                              free=len(roots))
        waves += 1
        new = {}
        for root in roots:
            if root in new:
                continue
            weights, todo, conflict = {root: Fraction(1)}, [root], False
            while todo:
                j = todo.pop()
                for k, r in edges[j]:
                    w = weights[j]*r
                    if k not in weights:
                        weights[k] = w
                        todo.append(k)
                    elif weights[k] != w:
                        conflict = True
            zero = bool(forced.intersection(weights))
            contradictions += int(conflict and not zero)
            for j, w in weights.items():
                new[j] = None if zero or conflict else (root, w)
        for j, pair in enumerate(projection):
            if pair is not None:
                k, w = pair
                v = new[k]
                projection[j] = None if v is None else (v[0], v[1]*w)


def closure(entry):
    case, ledger = entry['case'], entry['ledger']
    _, terms = inputs(case)
    rows = equations([symbols(p) for p in case['field']], [word(m) for m in terms])
    proj, residual, stats = contract(list(rows.values()), len(terms))
    states = ledger['states']
    short = states.get('S', states[''])
    require(stats['free'] == short['dim'] and len(residual) == short['rows'], 'closure mismatch')
    require(not residual and stats['free'] == int(ledger['positive']), 'pilot left a residual')
    v = {tuple(m): c for *m, c in short['answer']}
    for m, pair in zip(terms, proj):
        value = 0 if pair is None else pair[1]*v[terms[pair[0]]]
        require(v.get(m, 0) == value, 'lift mismatch')
    stats['zeros_free'] = states.get('Z', states[''])['dim']
    return stats


def best_unbounded(entry):
    """Free per-instance routing. A strict incumbent suffices even with ties."""
    ledger = entry['ledger']
    controls = ledger['full']
    path = min(controls, key=lambda k: controls[k]['work'])
    best = controls[path]['work']
    visited = 0
    order = 'SZDRLT'
    require(set(order) == set(ATOMS), 'incomplete search')

    def visit(node, prefix):
        nonlocal best, path, visited
        if node.cost >= best:
            return
        visited += 1
        price = node.cost + node.finish()[1]
        if price < best:
            best, path = price, prefix
        if not node.rows:
            return
        for op in order:
            if prefix.endswith(op):
                continue
            child = node.clone()
            tape, _ = child.sweep(op)
            if tape:
                visit(child, prefix+op)

    visit(System(*inputs(entry['case'])), '')
    return dict(work=best, path=path, visited=visited)


def analyze(out):
    seal = validate(out)
    summary, data = read(out/'summary.json'), evidence(out)
    require(digest(data) == summary['evidence'] and summary['seed']['lock'] == seal, 'binding')
    groups = data['groups']
    details = {e['case']['name']: closure(e) for g in groups.values() for e in g}
    waves = Counter(v['waves'] for v in details.values())
    stats = dict(fields=len(details), waves={str(k): v for k, v in sorted(waves.items())},
                 zero_only_complete=sum(v['zeros_free'] == v['free'] for v in details.values()),
                 conflicting_components=sum(v['contradictions'] for v in details.values()),
                 fields_with_conflicts=sum(v['contradictions'] > 0 for v in details.values()))
    print('Closure', stats, flush=True)
    minima = {e['case']['name']: best_unbounded(e) for e in groups['check3']}
    optimum = sum(v['work'] for v in minima.values())
    panel = summary['panels']['check3']
    require(optimum <= panel['oracle']['work'], 'missed legal route')
    reg, levels = build()
    stage_a = sum(training(groups['dev1'], levels[1], reg).values())
    savings = panel['benchmark']['work']-optimum
    horizon = summary['limits']['horizon']
    economy = dict(stage_a=stage_a, optimum=optimum, savings=savings,
                   max_return=horizon*savings, recovers_a=horizon*savings >= stage_a,
                   visited=sum(v['visited'] for v in minima.values()))
    print('Arbitrary depth', economy, flush=True)
    return dict(summary=digest(summary), source=sha256((HERE/'bound.py').read_bytes()).hexdigest(),
                closure=stats, details=details, oracle=economy, minima=minima)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    target = parser.parse_args().out
    result = analyze(target)
    file = target/'bound.json'
    if file.exists():
        require(result == read(file), 'bound drift')
    else:
        write(file, result)
