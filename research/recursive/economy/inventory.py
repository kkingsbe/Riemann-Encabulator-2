"""Independent census of all joins, attainable pairs and spans needed for rejection."""
from collections import Counter
import gzip

from ..codes.truth import REPS
from ..scaling.policy import canonical, digest, require
from .domain import lemmas, original, row, transfer
from .native import HERE
from .reference import output, proof, left_words, right_words, restricted, verify_premises
from .run import load, save, validate


def example(pair, recipe, args, span, defect):
    p, f, q, g, _, _ = args
    # A shorter test retains at least one spurious preimage of a missing triple.
    event = next(t for t in range(8) if defect >> t & 1 and
                 restricted(p, f, q, (1 << span)-1).isdisjoint(right_words(q, g)[t]))
    actual = left_words(p, f, q, 0)
    short = restricted(p, f, q, (1 << (span-1))-1)
    preimages = right_words(q, g)[event]
    false = sorted(short.intersection(preimages)-actual)
    require(false and not actual.intersection(preimages), 'not a separating word')
    return dict(pair=list(pair), recipe=list(recipe), parents=[[p, f], [q, g]], triple=event,
                preimages=len(preimages), spurious=false, width=q+2, required=span)


def enumerate_bank(laws, pool):
    counts = Counter()
    spans = Counter()
    examples = {}
    rows = []
    methods = (('hand', [10*1024+15]), ('compact', [8*1024+15, 9*1024+15, 10*1024+31]))
    for pair, choices in pool.items():
        hits = 0
        for recipe in choices:
            args = row(laws, recipe)
            p, f, q, g, r, t = args
            defect, table = output(*args)
            hits += int(not defect)
            counts.update(joins=1, valid=int(not defect), missing=int(bool(defect & 255)),
                          inactive=int(defect >= 256), both=int(defect >= 256 and bool(defect & 255)))
            rows.append([*recipe, defect, None if defect else table])
            for name, ops in methods:
                reasons = [proof(p, f, q, g, op) for op in ops]
                require(all(not z & ~defect for z in reasons), 'false rejection')
                counts[name] += int(any(reasons))
            ends = sum(proof(p, f, q, g, (e << 10) | ((1 << q)-1)) for e in (8, 9))
            require(ends == defect & 768, 'full endpoint discrepancy')
            if ends:
                spans['endpoint'] += 1
            elif defect:
                for d in range(4, q+3):
                    if proof(p, f, q, g, (10 << 10) | ((1 << d)-1)):
                        spans[str(d)] += 1
                        if d > 5 and str(d) not in examples:
                            examples[str(d)] = example(pair, recipe, args, d, defect)
                        break
                else:
                    raise ValueError('full output test incomplete')
        counts['pairs'] += 1
        counts['possible'] += int(hits > 0)
        counts['mixed'] += int(0 < hits < len(choices))
    counts['families'] = len({REPS[p[0]] for p in pool})
    counts['bound_misses'] = sum(v for k, v in spans.items() if k not in ('endpoint', '4', '5', '6'))
    require(counts['valid']+sum(spans.values()) == counts['joins'], 'join partition')
    return dict(counts=dict(counts), spans=dict(spans), examples=examples, digest=digest(rows)), rows


def inventory(out):
    receipt = validate(out, 'test')
    file = out/'transfer.json'
    verify_premises(load(file))
    extended = transfer(file, receipt['generator'])
    evidence = {}
    result = dict(common_pairs=len(set(original()) & set(extended[1])))
    for panel, laws, pool in [('held', lemmas(), original()), ('transfer', *extended)]:
        result[panel], evidence[panel] = enumerate_bank(laws, pool)
        print(panel, result[panel]['counts'], result[panel]['spans'], flush=True)
        print(result[panel]['examples'], flush=True)
    path = out/'witnesses.json.gz'
    if path.exists():
        with gzip.open(path) as archive:
            require(archive.read() == canonical(evidence), 'witness drift')
    else:
        with gzip.open(path, 'xb') as archive:
            archive.write(canonical(evidence))
    path = out/'inventory.json'
    if path.exists():
        require(result == load(path), 'inventory drift')
    else:
        save(path, result)


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, nargs='?', default=HERE/'results')
    inventory(parser.parse_args().out)
