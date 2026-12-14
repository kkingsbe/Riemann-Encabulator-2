"""Post-assessment diagnostics. No effect on the locked decision."""
from concurrent.futures import ProcessPoolExecutor
from statistics import mean
import argparse

from .core import Meter, STAGES
from . import checker, search
from .engine import deploy, unpack, values, MODES
from .trial import lineage, same
from .study import OUT, read, write, entries
from ..library import require, encode


def disable(book, keep, index, ref):
    """Remove the last policy change only. The proof checker retains every fact."""
    m = Meter()
    m.pay('load', len(encode(book)))
    table = search.conflicts(book['patterns'], m)
    context = checker.relations(book['patterns'], [], m)
    facts = unpack(book)
    active = unpack(keep)
    lo, hi = STAGES[index]
    for k, rule in zip(range(lo, hi+1), ref['output']['rules'], strict=True):
        code = search.program(active, k, 'full', m)
        row = search.discover(k, code, table, [], m)
        checker.verify(k, row, facts, context, m)
        require(row == rule['cells'], 'policy-only fork changed answer')
        m.pay('publish', 2*len(encode(rule)))
        active[k] = facts[k] = row
    return m.total


def stress(args):
    run, transfer = args
    sequence = run['arms']['full']
    root, a, b, c = lineage(run['patterns'], sequence)
    laws = transfer['answers']['full']['output']
    fresh = (laws['patterns'], laws['blocked'])
    long = [deploy(source, fresh, lengths=(14, 15)) for source in (b, c)]
    same(*long)
    return dict(seed=run['seed'], family=run['family'],
                maskA=[sequence[1]['cost']['total'], disable(a, root, 1, sequence[1])],
                maskB=[sequence[2]['cost']['total'], disable(b, a, 2, sequence[2])],
                long=[x['cost']['total'] for x in reversed(long)], answers=long)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    folder = OUT/'assessment'
    with ProcessPoolExecutor(args.workers) as pool:
        records = list(pool.map(stress, zip(entries(folder/'training.jsonl.gz'),
                                            entries(folder/'evaluation.jsonl.gz'), strict=True)))
    stats = {}
    for key in ('maskA', 'maskB', 'long'):
        gains = [1-row[key][0]/row[key][1] for row in records]
        stats[key] = dict(saving=mean(gains), wins=sum(x > 0 for x in gains),
                          min=min(gains), max=max(gains))
    report = dict(stats=stats, records=records)
    path = OUT/'stress.json'
    if path.exists():
        require(report == read(path), 'stress result changed')
    else:
        write(path, report)
    print(stats)


if __name__ == '__main__':
    main()
