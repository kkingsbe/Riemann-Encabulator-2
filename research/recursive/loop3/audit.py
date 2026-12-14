"""Post-run checks of decision depth, price bounds and calibration labels."""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import gzip
import json

from ..integrals.audit import identity, kernel, symbols, word
from ..integrals.fields import monomials
from ..persistent.engine import records
from ..persistent.library import digest, require
from .domain import HERE, SPEC
from .study import OUT, design, read, write


def split_masks(rows):
    return [sum(1 << i for i, r in enumerate(rows) if r['features'][f]) for f in SPEC['tests']]


def parts(mask, splits):
    for test in splits:
        left = test & mask
        if left and left != mask:
            yield left, mask ^ left


def min_depth(splits, labels):
    """Realize exactly the same leaf choices on these observations, ignoring path costs."""
    groups = Counter()
    for i, name in enumerate(labels):
        groups[name] |= 1 << i

    @lru_cache(None)
    def depth(mask):
        if any((mask & g) == mask for g in groups.values()):
            return 0
        return 1 + min(max(depth(a), depth(b)) for a, b in parts(mask, splits))
    return depth((1 << len(labels))-1)


def work_floor(rows):
    """Bit-mask recurrence with setup included only at the root of nontrivial trees."""
    masks = split_masks(rows)
    whole = (1 << len(rows))-1

    def leaf(mask):
        return min(sum(r['costs'][name] for i, r in enumerate(rows) if mask & (1 << i))
                   for name in SPEC['atoms'])

    @lru_cache(None)
    def price(mask):
        options = [leaf(mask)]
        for a, b in parts(mask, masks):
            options.append(price(a)+price(b)+mask.bit_count())
        return min(options)

    return min(leaf(whole), price(whole)+sum(r['inspect'] for r in rows))


def audit(out):
    summary = read(out/'summary.json')
    pilot = read(out/'pilot.json')
    require(read(out/'lock.json') == design() and digest(pilot) == summary['pilot'], 'protocol')
    with gzip.open(out/'proofs.json.gz') as stream:
        data = json.load(stream)
    require(digest(data) == pilot['evidence'], 'proof archive')
    all_rows, count = [], Counter()
    for group, report in zip(data, pilot['panels'], strict=True):
        rows = []
        for m in group:
            case = m['entry']['case']
            field = [symbols(p) for p in case['field']]
            terms = [word(t) for t in monomials(case['degree'])]
            n, _ = kernel(field, terms)
            require(n == int(m['row']['positive']), 'wrong rank')
            for k in SPEC['atoms']:
                rec = m['results'][k]
                require(rec['work'] == m['row']['costs'][k], 'price binding')
                if rec['answer']:
                    witness = identity(field, rec['answer'])
                    require(n == 1 and all(t in terms for t in witness), 'invalid witness')
                else:
                    require(not n, 'uncertified absence')
                count['decisions'] += 1
            rows.append(m['row'])
        require(work_floor(rows) == report['optimum']['work'], 'tree bound mismatch')
        all_rows.extend(rows)

    # Evaluate programs directly from parent records, independently of Library.route.
    env = {digest(dict(type=SPEC['type'], rule=name, parents=[])): (name, []) for name in SPEC['atoms']}

    def walk(key, row):
        name, parents = env[key]
        if not parents:
            return name, 0
        label, d = walk(parents[int(not row['features'][name])], row)
        return label, d+1

    def bill(key, rows):
        total = hits = 0
        for row in rows:
            name, depth = walk(key, row)
            work = row['costs'][name] + (row['inspect']+depth if depth else 0)
            total += work
            hits += row['positive'] and work <= row['cap']
        return dict(work=total, solves=hits)

    signatures = {tuple(r['features'][k] for k in SPEC['tests']): r for r in all_rows}
    examples = list(signatures.values())
    masks = split_masks(examples)
    table = {}
    journal = list(records(out/'journal'))
    arm = summary['arms']['recursive']
    require(journal[-1][0] == arm['status']['head'] == summary['restored'], 'head mismatch')
    for (_, block), report in zip(journal[1:], arm['reports'], strict=True):
        event, rows = block['event'], block['rows']
        old = set(env)
        for a in event['admitted']:
            key, body = a['key'], a['body']
            parents = body['parents']
            require(key == digest(body) and set(parents) <= old, 'ancestry')
            env[key] = body['rule'], parents
            require(bill(key, rows) == a['score'], 'admission price')
            for p in parents:
                score = bill(p, rows)
                require(score['work'] > a['score']['work'] and
                        score['solves'] <= a['score']['solves'], 'false improvement')
            observed = [walk(key, r) for r in examples]
            labels = [name for name, _ in observed]
            depth = min_depth(masks, labels)
            table[key] = dict(generation=event['generation'], minimum=depth, effect=digest(labels),
                              structural=1+max(table[p]['structural'] if p in table else 0 for p in parents),
                              observed=max(d for _, d in observed))
        idx = 2*event['generation']-1
        require(bill(report['key'], [m['row'] for m in data[idx]]) == report['transfer'],
                'transfer score')
    winner = read(out/'winner.json')['root']
    depths = Counter(str(v['minimum']) for v in table.values())
    return dict(summary=digest(summary), source=sha256((HERE/'audit.py').read_bytes()).hexdigest(),
                panels=len(data), decisions=count['decisions'], signatures=len(examples),
                unique=len({v['effect'] for v in table.values()}), depths=dict(depths),
                target=table[summary['target']], winner=table.get(winner), methods=table)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    target = parser.parse_args().out
    result = audit(target)
    file = target/'audit.json'
    if file.exists():
        require(read(file) == result, 'audit drift')
    else:
        write(file, result)
    print({k: v for k, v in result.items() if k != 'methods'})
