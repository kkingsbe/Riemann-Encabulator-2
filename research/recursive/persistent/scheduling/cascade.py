"""Post-run analysis. Withdraw every admitted repair and the longest chain's root."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import tempfile

from ..library import digest, require
from ..reductions.study import read, write
from .engine import SchedulingEngine
from .study import OUT, flatten, stream, tally


def analyze(out):
    original = SchedulingEngine(out/'journal')
    report = read(out/'summary.json')
    audit = read(out/'audit.json')
    require(original.status() == report['status'] and audit['report'] == digest(report),
            'primary result mismatch')
    entries = stream(original.config['seed'], 'mixed')
    base = flatten(original)
    chain = audit['longest']['mixed']['adaptive']
    repairs = [i for i, r in enumerate(base, 1) if r['saved'] == 'saved' and not r['tape']]
    ids = sorted(set(repairs) | set(chain[:-1]))
    effects, signs = [], Counter()
    with tempfile.TemporaryDirectory() as d:
        for i in ids:
            key = base[i-1]['proposal']
            removed = original.fork(Path(d)/str(i), cut=[i, key])
            alt = flatten(removed)
            require(alt[:i-1] == base[:i-1] and alt[i-1]['saved'] == 'withdrawn'
                    and alt[i-1]['work'] == base[i-1]['work'], 'cut mismatch')
            stats = tally(entries, alt)
            diff = stats['work']-original.status()['work']
            if i in repairs:
                signs['helps' if diff > 0 else 'hurts' if diff < 0 else 'neutral'] += 1
            if i == report['intervention']['cut'][0]:
                require(removed.status() == report['intervention']['status'], 'primary cut drift')
            effects.append(dict(event=i, key=key, delta_if_removed=diff, head=removed.head,
                                solves=stats['solves'], repaired=i in repairs,
                                uses=sum(bool(r['attempt'] and r['attempt']['key'] == key and
                                              r['attempt']['answer'] is not None) for r in base[i:]),
                                found_again=any(r['saved'] == 'saved' and r['proposal'] == key
                                                for r in alt[i:]),
                                chain_work=[alt[j-1]['work'] for j in chain],
                                chain_keys=[alt[j-1]['proposal'] for j in chain[:-1]]))
        restored = original.fork(Path(d)/'restored')
        require(restored.history == original.history and restored.head == original.head,
                'restore mismatch')
    return dict(report=digest(report), repairs=dict(signs), cuts=effects, restored=restored.head,
                chain=chain, chain_work=[base[j-1]['work'] for j in chain],
                source=sha256(Path(__file__).read_bytes()).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    out = parser.parse_args().out
    result = analyze(out)
    path = out/'cascade.json'
    if path.exists():
        require(result == read(path), 'intervention drift')
    else:
        write(path, result)
    print(result['repairs'], result['chain_work'])
    for item in result['cuts']:
        print(item['event'], item['delta_if_removed'], item['uses'], item['chain_work'],
              item['found_again'], item['solves'])
