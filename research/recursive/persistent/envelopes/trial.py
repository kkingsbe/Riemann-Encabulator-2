"""Paired runs. Search receives only its theory and the permitted parent."""
from functools import lru_cache
from time import process_time

from ..library import digest, require, encode
from .core import MAX, G, STAGES, LIMIT, challenge
from .engine import (MODES, empty, advance, join, deploy, values, certify, _run)


@lru_cache(None)
def base():
    book = empty([[d, 2*d] for d in range(1, G*MAX//2+1)])
    for i in range(3):
        book = join(book, advance(book, i))
    certify(book)
    return book


def same(reference, event):
    require(values(reference['output']) == values(event['output']), 'disagreement on an optimum')


def events(patterns, mode):
    book = empty(patterns)
    stream = []
    for i in range(len(STAGES)):
        event = advance(book, i, mode, universal=base() if mode == 'universal' else None)
        book = join(book, event)
        stream.append(event)
    return stream


def lineage(patterns, stream):
    history = [empty(patterns)]
    for event in stream:
        history.append(join(history[-1], event))
    return history


def intervene(patterns, stream, index):
    """At the cutoff remove a publication, including any of its descendants.

    Start three independent searches. Continue now, regenerate the last
    missing window only, or run the entire missing agenda. Restoring the
    original publication is a fourth rebuild, never a cached answer.
    """
    old = lineage(patterns, stream[:index])[-1]
    outcomes = {}
    for label in ('skip', 'last', 'repair', 'restore'):
        source = old
        rebuilt = []
        if label in ('last', 'repair'):
            start, end = STAGES[index]
            new = _run(old, range(start if label == 'repair' else end, end+1), 'full')
            if label == 'repair':
                require(encode(new) == encode(stream[index]), 'rediscovery changed')
            source = join(old, new)
            rebuilt.append(new)
        if label == 'restore':
            source = join(old, stream[index])
        for j in range(index+1, 3):
            recovery = rebuilt[0]['cost']['total'] if j == index+1 and rebuilt else 0
            successor = advance(source, j, limit=LIMIT-recovery)
            same(stream[j], successor)
            if label in ('restore', 'repair'):
                require(encode(successor) == encode(stream[j]), 'restore changed a descendant')
            source = join(source, successor)
            rebuilt.append(successor)
        outcomes[label] = rebuilt
    return outcomes


def fit(item):
    start = process_time()
    patterns = item['patterns']
    arms = {}
    for mode in MODES:
        stream = events(patterns, mode)
        for ref, observed in zip(arms.get('full', stream), stream, strict=True):
            same(ref, observed)
        arms[mode] = stream
    cuts = [intervene(patterns, arms['full'], i) for i in (0, 1)]
    return dict(**item, arms=arms, cuts=cuts), process_time()-start


def test(args):
    start = process_time()
    trained, key = args
    patterns = trained['patterns']
    fresh = challenge(patterns, digest([key, trained['seed']]))
    answers = {}
    for mode, stream in trained['arms'].items():
        books = lineage(patterns, stream)
        answers[mode] = deploy(books[-1], fresh, mode,
                               universal=base() if mode == 'universal' else None)
        if mode == 'full':
            for label, book in zip(('A', 'B'), books[1:3]):
                answers[label] = deploy(book, fresh)
    for event in answers.values():
        same(answers['full'], event)
    return dict(seed=trained['seed'], family=trained['family'], answers=answers), process_time()-start
