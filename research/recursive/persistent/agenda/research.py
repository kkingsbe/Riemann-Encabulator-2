"""Generate research questions, synthesize proof plans and measure their effects.

No assessment inputs, theory generator, file system or evaluator here.
Coordinates in plans are relative to the prospective theorem's conclusion.
"""
from collections import Counter
from itertools import combinations

from .calculus import WIDTH, ZERO, pattern, translate, verify


def observe(field, book, frozen=None):
    """Unresolved implications and successful but slow subproofs on practice data."""
    current = field.initial
    history, witnesses = [current], []
    for i in range(3):
        hits = field.layer(current, book)
        witnesses.append(hits)
        if frozen is None:
            for h in hits:
                current |= h
        else:
            current = frozen[i+1]
        history.append(current)
    return history, witnesses


def directions(field, book, history, witnesses):
    """At each delay infer the holes in the preceding proof layer.

    A question asks for an alternate support that can discharge these holes.
    Keep distinct sites and actual earlier proof instructions that made progress.
    """
    events = {}
    count = Counter()
    for depth in (1, 2):
        earlier = history[depth-1]
        active = {d:field.shift(earlier, d) for d in {p for r in book for p in r}}
        explanations = {}
        for i, rule in enumerate(book):
            waiting = witnesses[depth][i]
            if not waiting:
                continue
            # Sites where precisely these conditions are still missing.
            for size in range(1, min(len(rule), 2)+1):
                for holes in combinations(rule, size):
                    count['masks'] += 1
                    sites = waiting
                    for d in rule:
                        sites &= (~active[d] if d in holes else active[d])
                    if not sites:
                        continue
                    q = (i, holes)
                    item = events.setdefault(q, dict(lag=[0, 0], options={}))
                    item['lag'][depth-1] = sites.bit_count()
                    choices = {():sites}
                    for hole in holes:
                        if hole not in explanations:
                            explanations[hole] = [(j, field.shift(h, hole))
                                                  for j, h in enumerate(witnesses[depth-1]) if h]
                        count['unify'] += len(choices)*len(explanations[hole])
                        choices = {path+(j,):hits & h for path, hits in choices.items()
                                   for j, h in explanations[hole] if hits & h}
                    for plan, mask in choices.items():
                        item['options'].setdefault(plan, [0, 0])[depth-1] = mask
    return events, count


def compile_plan(book, q, choices):
    outer, holes = q
    facts = set(book[outer])-set(holes)
    proof = []
    for p, inner in zip(holes, choices, strict=True):
        facts.update(translate(p, d) for d in book[inner])
        proof.append([inner, *p])
    return pattern(facts), proof+[[outer, 0, 0]]


def propose(field, book, frozen=None):
    history, witnesses = observe(field, book, frozen)
    agenda, counts = directions(field, book, history, witnesses)
    known = [set(t) for t in book]
    candidates, record = {}, []
    for q, event in sorted(agenda.items()):
        i, holes = q
        row = dict(goal=[i, [list(d) for d in holes]], lag=event['lag'], plans=[])
        for path, masks in sorted(event['options'].items()):
            rule, proof = compile_plan(book, q, path)
            c = set(rule)
            counts['plans'] += 1
            if ZERO in c or c.intersection(holes):
                why = 'circular'
            elif len(c) > WIDTH:
                why = 'wide'
            elif rule in candidates:
                why = 'same'
            elif any(old <= c for old in known):
                why = 'subsumed'
            else:
                signal = [x.bit_count() for x in masks]
                # Estimate value from the late consequences and earlier
                # intermediates. A trial measures the downstream interaction.
                estimate = 2*signal[1]+signal[0]
                why = len(candidates)
                candidates[rule] = dict(rule=rule, proof=proof, q=len(record),
                                        signal=signal, estimate=estimate, cost=len(proof))
            row['plans'].append([*path, why])
        record.append(row)
    return history, record, list(candidates.values()), dict(counts)


def trial(field, book, baseline, p, frozen_book=None):
    verify(book, p['rule'], p['proof'])
    amended = [*(book if frozen_book is None else frozen_book), p['rule']]
    one = field.step(field.initial, amended)
    two = field.step(one, amended)
    return two & ~baseline[2]
