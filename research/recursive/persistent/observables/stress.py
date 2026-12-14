"""Exploratory specificity, specialist and double-budget checks after the sealed run."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from ..language.study import entries, write
from ..library import digest, encode, require
from .core import Exhausted, Meter, add, pack, system, term
from .discover import induce
from .engine import Library, audit_solution, experiment, solve_with
from .study import BUDGET, OUT
from .tasks import axes, product, total


def privileged(kind, root, n, question):
    """Supply the hidden grouping by hand. The engine must still infer all operators."""
    meter = Meter(BUDGET)
    try:
        lib = Library(question, meter)
        if kind == 'tandem':
            (a, b), _ = axes(root+' layers', 3*n, 2)
            views = [[add(x, y) for x, y in zip(a, b)]]
        else:
            views = []
        if kind == 'flows':
            blocks, _ = axes(root, n, 2)
            views.append([total(v) for v in blocks])
        else:
            blocks, _ = axes(root, n, 3)
            views.append([total(product(a, b) for a, b in zip(x, y))
                          for j, x in enumerate(blocks) for y in blocks[j:]])
        for features in views:
            doc = list(map(pack, features))
            meter.pay(len(encode(doc)))
            reduced, rest = induce(lib.objects[-1], features, meter)
            require(not rest, 'specialist action failed')
            lib.admit(dict(features=doc, reduced=reduced), meter)
        proof = solve_with(lib, meter, ordered=True)
        meter.pay(len(encode(proof)))
        audit_solution(question, proof, meter)
        return dict(status='proved', work=meter.work, proof=digest(proof))
    except Exhausted:
        return dict(status='budget', work=meter.work)


def counterfactual(args):
    record, case = args
    root, k, n = record['root'], record['kind'], record['size']
    question = case['question']
    arms = ('raw', 'ordered', 'peel', 'flat')
    if k == 'tandem':
        arms += ('one', 'recover')
    runs = {}
    for arm in arms:
        result = case['results'][arm]
        if result['status'] != 'proved':
            result = experiment(record['learned']['root'], question, arm, 2*BUDGET)
        require(result['status'] in ('budget', 'proved'), 'unexpected double-budget result')
        runs[arm] = dict(status=result['status'], work=result['work'],
                         proof=digest(result.get('solution')))
    # Swap the output images of two variables in just one operator.
    # Accept a mutated system only if a complete exact transport proof exists.
    import copy
    other = copy.deepcopy(question)
    images = other['actions'][0][1]
    images[0], images[1] = images[1], images[0]
    meter = Meter(2*BUDGET)
    storage = Library.load(record['learned'], meter)
    shifted = storage.transfer(other, meter)
    return dict(workload=k, root=root, runs=runs, shifted=shifted is not None,
                hand=privileged(k, root, n, question))


def physical(kind, n):
    """A single nonlinear recurrence or differential equation without calibration."""
    x = [term(i) for i in range(n)]
    y = [term(i+n) for i in range(n)]
    terms = y if kind == 'map' else x
    s = total(product(v, v) for v in terms)
    s[()] = 1
    second = ([add(product(v, s), u, -1) for u, v in zip(x, y)] if kind == 'map' else
              [product(u, {m: -a for m, a in s.items()}) for u in x])
    return system(2*n, [(kind, y+second)])


def run(out, workers):
    base = out/'assessment'
    cases = zip(entries(base/'libraries.jsonl.gz'), entries(base/'proofs.jsonl.gz'), strict=True)
    totals = {}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(counterfactual, cases))
    for row in rows:
        c = totals.setdefault(row['workload'], Counter())
        c['hand'] += row['hand']['status'] == 'proved'
        c['hand_work'] += row['hand']['work']
        c['still_closed'] += row['shifted']
        yes = set()
        for mode, r in row['runs'].items():
            c[mode] += r['status'] == 'proved'
            if r['status'] == 'proved':
                yes.add(mode)
        c['direct'] += bool(yes & {'raw', 'ordered', 'peel'})
    examples = {}
    for kind in ('map', 'flow'):
        doc = physical(kind, 6)
        examples[kind] = {}
        for mode in ('cold', 'raw'):
            proof = experiment(doc, doc, mode, BUDGET)
            examples[kind][mode] = dict(status=proof['status'], work=proof['work'],
                                        solution=proof['solution'])
    return dict(totals=totals, rows=rows, examples=examples)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=OUT)
    p.add_argument('--save', action='store_true')
    p.add_argument('--workers', type=int, default=4)
    a = p.parse_args()
    result = run(a.out, a.workers)
    path = a.out/'stress.json'
    if a.save:
        write(path, result)
    else:
        require(encode(result) == path.read_bytes(), 'stress drift')
    print(result['totals'])
