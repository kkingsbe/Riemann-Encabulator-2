"""Post-run comparison of derived proofs with the compact rule on both full catalogues."""
from collections import Counter
from pathlib import Path
import gzip
import json

from ..economy.domain import original, row
from ..economy.reference import proof
from ..scaling.policy import digest, key, require
from .domain import lemmas, transfer
from .experiment import N, decode, waves
from .native import HERE
from .reference import groups, menu
from .run import load, save, stream, validate


def contained(end, window):
    return end.bit_length() <= 4 and window.bit_length() <= 5


def census(out):
    validate(out, 'fit')
    test = validate(out, 'test')
    inv = load(out/'inventory.json')
    with gzip.open(out/'witnesses.json.gz') as file:
        data = json.load(file)
    counts = Counter(tuple(rec['model'][8:10]) for rec in stream(out, 'fit'))
    require(sum(counts.values()) == N, 'missing fit')
    record = dict(contained=sum(n for pair,n in counts.items() if contained(*pair)))
    programs = {pair: set(op for code in menu(*pair)[3:] for op in code) for pair in counts}
    fixed = set(menu(0,0)[2])
    ops = fixed.union(*programs.values())
    for name, laws, pool in [('held', lemmas(), original()),
                             ('transfer', *transfer(out/'transfer.json', test['generator']))]:
        require(digest(data[name]) == inv[name]['digest'], 'census drift')
        rejected = {op: set() for op in ops}
        for i,j,defect,_ in data[name]:
            args = row(laws, (i,j))
            for op in ops:
                reason = proof(*args[:4], op)
                if reason:
                    require(reason & defect, 'false rejection')
                    rejected[op].add((i,j))
        prior = set.union(*(rejected[c] for c in fixed))
        extras = set()
        entries = []
        for pair,n in sorted(counts.items()):
            found = set().union(*(rejected[c] for c in programs[pair]))
            added = found-prior
            require(not contained(*pair) or not added, 'projection dominance')
            extras.update(added)
            entries.append([*pair,n,len(found),len(added),len(prior-found)])
        pairs = [list(k) for k,choices in pool.items() if extras.intersection(choices)]
        record[name] = dict(compact=len(prior), distinct_additions=len(extras), affected_pairs=pairs,
                            runs_with_additions=sum(z[2] for z in entries if z[4]), by_masks=entries,
                            extra_joins=[list(z) for z in sorted(extras)])
    return record


def opportunities(out, result):
    """Count extra rejections available to each menu before its first hit."""
    test = validate(out, 'test')
    totals = {}
    with gzip.open(out/'witnesses.json.gz') as file:
        valid = {name: {(i,j) for i,j,mask,_ in entries if not mask}
                 for name,entries in json.load(file).items()}
    for name, laws, pool in [('held', lemmas(), original()),
                             ('transfer', *transfer(out/'transfer.json', test['generator']))]:
        extras = {tuple(z): row(laws, z)[:4] for z in result[name]['extra_joins']}
        counts = Counter()
        for rec in stream(out, 'fit'):
            masks = rec['model'][8:10]
            if contained(*masks):
                continue
            codes = {c for option in menu(*masks)[3:] for c in option}
            possible = {z for z, args in extras.items() if any(proof(*args,c) for c in codes)}
            seed = key(test['seed'], rec['i'], name)
            held = rec['groups']['held'] if name == 'held' else None
            before = counts['encountered']
            for tasks in waves(pool, held, seed):
                for _, choices in tasks:
                    if possible.isdisjoint(choices):
                        continue
                    counts['offered'] += len(possible.intersection(choices))
                    for z in (z for group in groups(choices, laws) for z in group):
                        counts['encountered'] += int(z in possible)
                        if z in valid[name]:
                            break
            counts['runs_with_opportunity'] += int(counts['encountered'] > before)
        totals[name] = counts
    return totals


def deployed(out):
    """Compare two actual traces on the identical grouped path, through exhaustion."""
    validate(out, 'test')
    totals = {'held': Counter(), 'transfer': Counter()}
    for rec in stream(out, 'test'):
        for name, counts in totals.items():
            arms = rec['panels'][name]['arms']
            extra = missed = 0
            for x,y in zip(arms['learned'][0], arms['group_compact'][0], strict=True):
                for a,b in zip(x,y, strict=True):
                    action, reason = decode(a)
                    previous = decode(b)[1]
                    require(bool(reason) == bool(previous), 'mismatched first hit')
                    if reason > 0 >= previous:
                        require(action >= 3, 'prior screen exceeded compact')
                        extra += 1
                    if previous > 0 >= reason:
                        missed += 1
            counts.update(extra=extra, missed=missed, runs_with_extra=int(extra>0))
    return totals


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, nargs='?', default=HERE/'results')
    result = census(dest := parser.parse_args().out)
    path = dest/'coverage.json'
    if path.exists():
        require(result == load(path), 'coverage drift')
    else:
        save(path, result)
    print('Contained by span', result['contained'])
    for name in ('held', 'transfer'):
        block = result[name]
        print(name, block['distinct_additions'], 'extra joins across', len(block['affected_pairs']),
              'pairs, in', block['runs_with_additions'], 'fits')
    observed = deployed(dest)
    path = dest/'deployed.json'
    if path.exists():
        require(observed == load(path), 'deployment drift')
    else:
        save(path, observed)
    print(observed)
    potential = opportunities(dest, result)
    path = dest/'opportunities.json'
    if path.exists():
        require(potential == load(path), 'opportunity drift')
    else:
        save(path, potential)
    print(potential)
