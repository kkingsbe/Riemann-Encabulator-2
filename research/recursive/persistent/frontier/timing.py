"""Measure again, without reselecting the analysis from the new times."""
from hashlib import sha256
from random import Random
import argparse

from .study import OUT, HERE, ORDERS, entries, store, read
from .trial import execute, ARMS
from .score import contrast
from ..library import digest, require

COMPARISONS = ('learn', 'limit8', 'limit9', 'limit10', 'limit11')
NAMES = (*COMPARISONS, 'index')
REPEATS = 3


def run(out):
    ARMS.update(index=('guard', 0), limit11=('global', 0, 10, 11))
    folder = out/'assessment'
    jobs = list(entries(folder/'receipts.jsonl.gz'))
    graphs = {item['root']:item['graph'] for item in read(folder/'networks.json')}
    records = []
    for i, job in enumerate(jobs):
        samples = []
        for r in range(REPEATS):
            methods = list(NAMES)
            Random(digest([job['root'], job['order'], r, 'clock'])).shuffle(methods)
            sample = {}
            for m in methods:
                event, time = execute(graphs[job['root']], job['variants'], m)
                if m in job['results']:
                    require(event == job['results'][m], 'repeated receipt differs')
                else:
                    require([x[0] for x in event['answers']] ==
                            [x[0] for x in job['results']['learn']['answers']], 'different optimum')
                sample[m] = dict(**time, work=event['cost'])
            samples.append(sample)
        records.append(dict(root=job['root'], order=job['order'], samples=samples))
        if (i+1) % 8 == 0:
            print(i+1, 'of', len(jobs), flush=True)
    return records


def report(records):
    result = {}
    for order in ORDERS:
        data = [r for r in records if r['order'] == order]
        require(len(data) == 24 and len(set(r['root'] for r in data)) == 24, 'timing inputs')
        doc = result[order] = {}
        for metric in ('wall', 'cpu', 'work'):
            rows = [{k:sum(x[k][metric] for x in r['samples']) for k in NAMES} for r in data]
            doc[metric] = contrast(rows, COMPARISONS)
            doc[metric]['other_index'] = contrast(rows, ('learn', 'index'))
            x = doc[metric]
            print(order, metric, x['leader'], x['saving'], x['interval'], x['other_index']['saving'])
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--measure', action='store_true')
    args = parser.parse_args()
    replay = not args.measure
    spec = {s:sha256((HERE/s).read_bytes()).hexdigest() for s in ('TIMING.md', 'timing.py')}
    spec['primary'] = digest(read(OUT/'assessment'/'summary.json'))
    store(OUT/'timing-lock.json', spec, replay)
    path = OUT/'timing-raw.json'
    if args.measure:
        store(path, run(OUT), False)
    records = read(path)
    store(OUT/'timing.json', dict(raw=digest(records), results=report(records)), replay)
