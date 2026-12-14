"""Post-run ceilings for choosing among recorded bills with the histories fixed."""
import argparse
import gzip
import json
from pathlib import Path

from ..library import digest, require
from ..reductions.study import read, write
from .study import OUT


def bounds(out):
    report = read(out/'summary.json')
    evidence = json.loads(gzip.decompress((out/'proofs.json.gz').read_bytes()))
    require(digest(evidence) == report['evidence'], 'evidence drift')
    result = {}
    for order, group in evidence.items():
        runs = group['runs']
        envelopes = {}
        for name, methods in [('inheritance', ['adaptive', 'no_inherit']),
                              ('including_fixed', ['adaptive', 'no_inherit', 'fixed']),
                              ('including_cold', ['adaptive', 'no_inherit', 'fixed', 'cold'])]:
            best = min(sum(r['work'] for r in runs[a]) for a in methods)
            free = sum(min(r['work'] for r in row)
                       for row in zip(*(runs[a] for a in methods), strict=True))
            envelopes[name] = dict(best=best, free=free, maximum_saving=best-free,
                                   clears_five=20*free <= 19*best)
        # Keep routing and registration charges, grant free cache warming and unchanged
        # downstream choices. Only refund a trial or replace its bill by a full solve.
        a, b = runs['no_inherit'], runs['cold']
        failures = sum(r['attempt']['work'] for r in a if r['event'] == 'fallback')
        costly = sum(max(0, r['attempt']['work']-s['work']) for r, s in zip(a, b, strict=True)
                     if r['event'] in ('witness', 'full_rank'))
        result[order] = dict(envelopes=envelopes,
                             trial_refund=dict(baseline=sum(r['work'] for r in a),
                                               failures=failures, costly_successes=costly))
    return dict(evidence=report['evidence'], results=result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    out = parser.parse_args().out
    data = bounds(out)
    path = out/'bounds.json'
    if path.exists():
        require(read(path) == data, 'bound drift')
    else:
        write(path, data)
    print(data)
