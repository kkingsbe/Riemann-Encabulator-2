"""After the pilot, close the selector language at each degree without a length cap."""
import argparse
from collections import Counter
from hashlib import sha256
from heapq import heapify, heappop, heappush
from pathlib import Path

from .audit import check_row, identity, symbols
from .fields import DEGREE, GROUPS, HERE, OUT, digest, monomials, read, require
from .gate import better, ordered
from .language import TESTS, atom, pack
from .panel import cost, restrict, score, subspace
from .run import read_data, validate, write
from .solver import inputs, solve


def closure(degree):
    """Minimum expanded nodes per mask. Combine each finalized pair exactly once."""
    terms = monomials(degree)
    queue = [(1, pack(atom(name, a, degree) for a in terms), name) for name in TESTS]
    heapify(queue)
    sizes, proof, tentative = {}, {}, {}
    while queue:
        size, mask, recipe = heappop(queue)
        if mask in sizes:
            continue
        for x, previous in sizes.items():
            price = size+previous+1
            for op, y in (('and', mask & x), ('or', mask | x)):
                if y not in sizes and price < tentative.get(y, price+1):
                    tentative[y] = price
                    heappush(queue, (price, y, [op, mask, x]))
        sizes[mask] = size
        proof[mask] = recipe
    # Check every inequality and a realizing tree for each minimum.
    for m, size in sizes.items():
        body = proof[m]
        if isinstance(body, str):
            require(size == 1 and m == pack(atom(body, a, degree) for a in terms), 'primitive')
        else:
            op, x, y = body
            require(size == 1+sizes[x]+sizes[y] and m == (x & y if op == 'and' else x | y),
                    'expansion')
        for x in sizes:
            require(max(sizes[m & x], sizes[m | x]) <= size+sizes[x]+1, 'closure inequality')
    return sizes, proof


def shortcut(row, seed):
    """Type zero has b = grad Q. Recover the integer coefficients of 2Q."""
    case = row['case']
    if not case['family'].endswith('-0'):
        return False
    polynomial = []
    for i in range(3):
        for j in range(2):
            z = int(digest([seed, case['name'], ['B', i, j]])[:12], 16)
            coeff = (1 if z & 1 else -1)*(1+z//2 % 7)
            e = [0]*3
            e[i] = j+1
            polynomial.append([*e, (2-j)*coeff])
    identity([symbols(p) for p in case['field']], sorted(polynomial))
    return True


def evaluate(rows, degree, sizes):
    all_scores = {m: score(rows, [cost(row, [m]*3, n) for row in rows])
                  for m, n in sizes.items()}
    controls = [m for m in sizes if sizes[m] == 1]
    fixed = [all_scores[m] for m in controls]
    fixed.extend(score(rows, [row['full'][name]['work'] for row in rows])
                 for name in ('dense', 'sparse', 'peel'))
    benchmark = min(fixed, key=lambda s: (s['work'], -s['solves']))
    winner = ordered(all_scores, all_scores)
    useful = {m for m, s in all_scores.items() if better(s, benchmark)}
    return dict(degree=degree, masks=len(sizes), best_mask=str(winner),
                best_work=all_scores[winner]['work'], best_solves=all_scores[winner]['solves'],
                fixed=benchmark, useful=len(useful)), useful


def bound(out):
    validate(out)
    data = read_data(out)
    summary = read(out/'summary.json')
    require(digest(data) == summary['evidence'], 'archive')
    tables, panels, reduced = {}, {}, {}
    possible, subset, tally = {}, {}, Counter()
    for group, d in zip(GROUPS, DEGREE):
        if d not in tables:
            tables[d] = closure(d)
        sizes, proof = tables[d]
        rows = data[group]
        other = []
        for row in rows:
            field, terms = inputs(row['case'])
            if shortcut(row, summary['draw']['public_seed']):
                tally['quadratics'] += 1
                tally['perturbed_quadratics'] += int(not row['planted'])
            else:
                other.append(row)
            face = pack(0 in a for a in terms)
            tally['face_without_fallback'] += bool(row['probes'][str(face)]['answer'])
            for m in sizes:
                mask = restrict(d, bool(row['case']['known']), m)
                if str(mask) not in row['probes']:
                    rec = solve(field, subspace(terms, mask), 'peel')
                    row['probes'][str(mask)] = rec
                    tally['extra_solves'] += 1
            check_row(row, tally)
        panels[group], possible[group] = evaluate(rows, d, sizes)
        reduced[group], subset[group] = evaluate(other, d, sizes)
        panels[group]['maximum_nodes'] = max(sizes.values())
        panels[group]['table'] = digest([[m, n, proof[m]] for m, n in sizes.items()])
        require(panels[group]['best_work'] <= summary['groups'][group]['optimum']['work'],
                'broader search')
        print(group, panels[group], 'without type zero', reduced[group], flush=True)
    def overlap(w):
        return {str(i): len(w['dev'+str(i)] & w['check'+str(i)]) for i in (2, 3)}
    return dict(panels=panels, without_quadratic_templates=reduced,
                shared=overlap(possible), shared_without=overlap(subset),
                counts=dict(tally), summary=digest(summary),
                source=sha256((HERE/'bound.py').read_bytes()).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    dest = parser.parse_args().out
    result = bound(dest)
    path = dest/'bound.json'
    if path.exists():
        require(read(path) == result, 'bound changed')
    else:
        write(path, result)
    print(result['counts'], result['shared'], result['shared_without'])
