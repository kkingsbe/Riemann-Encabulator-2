"""Proof-carrying filters, exact restart and branch reconstruction."""
import json
from pathlib import Path

from . import checker, direct, search
from .core import LIMIT, STAGES, Meter, validate
from ..engine import records, commit
from ..library import require, encode, digest

MODES = ('full', 'flat', 'basic', 'span', 'first', 'sorted', 'rank', 'direct', 'universal')
CHECKS = {'check_setup', 'check_index', 'check_prefix', 'check_move', 'refute', 'witness'}


def empty(patterns):
    validate(patterns, [])
    return dict(patterns=patterns, rules=[])


def unpack(book):
    return {r['gaps']: r['cells'] for r in book['rules']}


def certify(book):
    """Establish trust on external import. An untrusted digest alone never suffices."""
    require(set(book) == {'patterns', 'rules'} and type(book['rules']) is list, 'archive shape')
    bill = Meter()
    context = checker.relations(book['patterns'], [], bill)
    tested = {}
    for rule in book['rules']:
        k = rule['gaps']
        require(set(rule) == {'gaps', 'cells'} and k not in tested, 'duplicate or malformed rule')
        checker.verify(k, rule['cells'], tested, context, bill)
        tested[k] = rule['cells']
    return bill.total


def values(book):
    return [[r['gaps'], [cell[0] for cell in r['cells']]] for r in book['rules']]


def _run(source, lengths, mode, *, fresh=None, limit=LIMIT, universal=None):
    """Internal branch on a locally certified, immutable parent.

    Fresh rows with holes are conclusions only. They never enter the source
    theory or supply translation-invariant pruning on another row.
    """
    bill = Meter(limit)
    raw = encode(source)
    bill.pay('load', len(raw))
    parent = json.loads(raw)
    patterns, blocked = fresh if fresh else (parent['patterns'], [])
    require(all(pair in patterns for pair in parent['patterns']), 'weakened theory')
    table = search.conflicts(patterns, bill)
    context = checker.relations(patterns, blocked, bill)
    prior = unpack(parent)
    publications, trace = [], []
    for k in lengths:
        require(all(i < k for i in prior), 'future rule')
        active = prior
        if mode == 'universal':
            require(universal and all(p in patterns for p in universal['patterns']), 'invalid base')
            active = unpack(universal)
        if mode == 'direct':
            row = direct.solve(k, active, table, blocked, bill)
        else:
            code = search.program(active, k, 'full' if mode == 'universal' else mode, bill)
            row = search.discover(k, code, table, blocked, bill)
        checker.verify(k, row, prior, context, bill)
        rule = dict(gaps=k, cells=row)
        packed = encode(rule)
        bill.pay('publish', 2*len(packed))
        rule = json.loads(packed)
        publications.append(rule)
        trace.append([k, digest(rule), bill.total])
        if not fresh:
            prior[k] = rule['cells']
    output = dict(patterns=patterns, rules=publications)
    if fresh:
        output['blocked'] = blocked
    costs = dict(total=bill.total, parts=dict(bill.parts), trace=trace,
                 proposal=bill.total-sum(bill.parts[key] for key in CHECKS),
                 states=bill.parts['expand']//(10 if mode == 'direct' else 6))
    return dict(parent=digest(parent), output=output, cost=costs)


def join(source, event):
    data = event['output']
    require(event['parent'] == digest(source) and set(data) == {'patterns', 'rules'}
            and data['patterns'] == source['patterns'], 'wrong proof scope')
    return dict(patterns=source['patterns'], rules=source['rules']+data['rules'])


def advance(source, number, mode='full', **kwargs):
    start, end = STAGES[number]
    return _run(source, range(start, end+1), mode, **kwargs)


def deploy(source, task, mode='full', lengths=(12, 13), **kwargs):
    return _run(source, lengths, mode, fresh=task, **kwargs)


def checkpoint(path, patterns, events):
    folder = Path(path)
    folder.mkdir(parents=True)
    parent = commit(folder, 0, None, empty(patterns))
    for i, event in enumerate(events, 1):
        parent = commit(folder, i, parent, event)


def restart(path):
    history = iter(records(Path(path)))
    _, library = next(history)
    require(library == empty(library['patterns']), 'bad genesis')
    for i, (_, event) in enumerate(history):
        require(encode(advance(library, i)) == encode(event), 'failed deterministic restart')
        library = join(library, event)
    return library
