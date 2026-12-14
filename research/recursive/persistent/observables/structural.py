"""Independent negative cases and restart/withdrawal checks for a nested example."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from ..language.study import entries
from ..library import digest, encode, require
from .checker import verify_view, verify_solution
from .core import Meter
from .engine import Journal, Library, audit_solution, experiment


def rejected(check):
    try:
        check()
    except ValueError:
        return True
    raise ValueError('checker accepted damaged evidence')


def restore(record, case, budget):
    archive = record['learned']
    source = archive['root']
    question = case['question']
    expected = case['results']['full']
    with TemporaryDirectory() as temp:
        path = Path(temp)/'journal'
        obj = Journal.start(path, source)
        for _ in archive['links']:
            require(obj.step(budget), 'missing reduction')
            obj = Journal(path)
        require(obj.lib.export() == archive, 'restart drift')
        journal = obj.head
    variants = {}
    for mode in ('cold', 'recover', 'full'):
        result = experiment(source, question, mode, budget)
        result.pop('learned', None)
        recorded = {k: v for k, v in case['results'][mode].items()
                    if k not in ('levels', 'archive_hash')}
        require(encode(result) == encode(recorded), 'removal or restoration drift')
        variants[mode] = result['status']
    proof = expected['solution']
    final = Library.load(proof['archive'], Meter(10**8))
    require(final.objects[-1]['arity'] == 1, 'missing invariant publication')
    audit_solution(question, proof, Meter(10**8))
    tests = {}
    for kind in ('map', 'flow'):
        view = {k: deepcopy(archive['links'][0][k]) for k in ('features', 'reduced')}
        actions = view['reduced']['actions']
        j = next(i for i, (label, _) in enumerate(actions) if label == kind)
        actions[j][1][0] = [[[], 19]]
        tests[kind] = rejected(lambda: verify_view(source, view, Meter(10**8)))
    forged = deepcopy(proof)
    forged['integrals'][0] = [[[0], 1]]
    tests['lift'] = rejected(lambda: audit_solution(question, forged, Meter(10**8)))
    tests['constant'] = rejected(lambda: verify_solution(question, [[[], 1]], Meter(10**8)))
    return dict(root=record['root'], journal=journal, replay=variants, corruptions_rejected=tests,
                solution=digest(proof), arities=[s['arity'] for s in final.objects])


def witness(folder, budget):
    for record, case in zip(entries(folder/'libraries.jsonl.gz'),
                            entries(folder/'proofs.jsonl.gz'), strict=True):
        if (record['kind'] == 'tandem' and len(record['learned']['links']) >= 2
                and case['results']['full']['status'] == 'proved'):
            return restore(record, case, budget)
    raise ValueError('no verified nested case')
