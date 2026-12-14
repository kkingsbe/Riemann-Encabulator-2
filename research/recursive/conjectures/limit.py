"""Post-assessment analysis. Which original edge already solves the family relation?"""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path

from ..codes.truth import REPS
from ..scaling.policy import digest, require
from .domain import OUT, SHAPES, leaves, read, rule_path
from .evidence import unpack
from .proof import certify
from .run import evidence, write


def same_edges(labels):
    return [i for i in range(3) if labels[i] == labels[0] and labels[i+1] == labels[3]]


def realizations(claims):
    # Four labels suffice for every equality pattern of four classes.
    flags = ('low', 'high', 'coverage')
    plans = []
    for labels in product(range(4), repeat=4):
        if labels[0] == labels[-1] or any(a == b for a, b in zip(labels, labels[1:])):
            continue
        for status in product((False, True), repeat=6):
            if any(not status[3*j+flags.index(f)] for j, role in enumerate(('prefix', 'suffix'))
                   for f in claims[role]['rules']):
                continue
            strict = any(labels[j] != labels[j+2] and all(status[3*j:3*j+3]) for j in range(2))
            if not strict:
                plans.append((labels, status))
    return plans


def common_edges(sequences):
    possible = set(range(3))
    for labels in sequences:
        possible.intersection_update(same_edges(labels))
    return sorted(possible)


def analysis(out):
    model = read(out/'fit.json')
    summary = read(out/'summary.json')
    require(digest(model) == summary['ticket']['fit'], 'fit changed')
    abstract = realizations(certify(model['laws']))
    abstract_forced = common_edges(labels for labels, status in abstract)
    require(abstract and abstract_forced == [0], 'family implication')
    inputs = {(r, t) for k, f, r, t in leaves()}
    empirical = []
    aggregate = Counter()
    examples = {}
    extra = set()
    paths = {}
    for key in ('development', *map(str, SHAPES)):
        data = evidence(out/(key+'.json.gz'))
        pane = summary['panels'].get(key)
        require(digest(data) == (pane['graph'] if pane else model['development']), 'data changed')
        y = unpack(data)
        counts = Counter()
        for a, b, c, k, z, _ in data['paths']:
            if z:
                continue
            p, q = y[a, b], y[b, c]
            rules = rule_path((a, b, c))
            labels = tuple(REPS[r] for r in rules)
            counts['valid'] += 1
            if not p.full and not q.full:
                empirical.append(labels)
                require(0 in same_edges(labels), 'unexpected new family')
                counts['strict_blocked'] += 1
                counts['same_literal_target'] += int(rules[1] == rules[3])
                if rules[1] != rules[3]:
                    examples.setdefault(key, dict(indices=[a,b,c], rules=list(rules),
                                                  families=list(labels), prefix=p.pending,
                                                  suffix=q.pending))
            for j, part in enumerate((p, q)):
                role = ('prefix', 'suffix')[j]
                require(part.words & 1, 'normalization')
                failed = [m for m in model['laws'][role]['empirical'] if not m & part.words]
                if failed:
                    counts[role+'_empirical_miss'] += 1
                    examples.setdefault(key+'_'+role, dict(indices=[a,b,c], rules=list(rules),
                                        clause=failed[0], support=part.words))
        if pane:
            extra.update(map(tuple, pane['added_pairs']))
            aggregate.update(counts)
        paths[key] = dict(counts)
    require(common_edges(empirical) == abstract_forced, 'observed implication')
    return dict(abstract_models=len(abstract), necessary_original_edges=abstract_forced,
                blocked_examples=examples, panels=paths, held=dict(aggregate),
                added_pairs=sorted(map(list, extra)), absent_from_original=sorted(map(list, extra-inputs)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, nargs='?', default=OUT)
    out = parser.parse_args().out
    result = analysis(out)
    dest = out/'limit.json'
    if dest.exists():
        require(read(dest) == result, 'limit drift')
    else:
        write(dest, result)
    print(result)
