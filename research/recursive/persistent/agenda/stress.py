"""Descriptive checks after the primary decision. No new fitting."""
from random import Random

from .review import Examiner
from .study import OUT, entries, read, check_lock, digest, store, require
from .engine import ARMS, CONTROLS
from .score import FAMILIES


def resampled(rows, other):
    r = Random(21783)
    values = [(x['arms']['auto']['new'], x['arms'][other]['new']) for x in rows]
    def gain(xs):
        a, b = map(sum, zip(*xs))
        return a/b-1
    sampled = sorted(gain(r.choices(values, k=len(values))) for _ in range(4000))
    return dict(gain=gain(values), interval=[sampled[50], sampled[-51]])


def probe(out):
    check_lock(out)
    folder = out/'assessment'
    tasks = read(folder/'theories.json')
    libraries = read(folder/'publications.json')
    grades = list(entries(folder/'exam.jsonl.gz'))
    require(digest(libraries) == read(folder/'seal.json')['outputs'], 'different papers')
    result = {}
    for fam in FAMILIES:
        rows = [x for x in grades if x['family'] == fam]
        comparisons = {m:resampled(rows, m) for m in ('stale', 'half', 'flat', 'frequency')}
        levels = [0]*4
        rate_tests = {str(p):{m:0 for m in ARMS} for p in (5, 25)}
        for data, lib, exam in zip(tasks, libraries, grades, strict=True):
            root = exam['root']
            require(root == data['root'] == lib['root'], 'different theory')
            if exam['family'] != fam:
                continue
            axioms = data['data']['axioms']
            # Six layers of five primitives and two layers of fifteen rules
            # both scan thirty templates. Their sequential depths differ.
            e = Examiner(axioms, exam['tasks'])
            inc = e.second
            for i in range(4):
                inc = e.apply(inc, e.base)
                levels[i] += sum((a ^ b).bit_count() for a, b in zip(e.second, inc))
            for rate, totals in rate_tests.items():
                rng = Random(digest([root, 'extra-v1', rate]))
                seeds = [sum((rng.randrange(100) < int(rate)) << i for i in range(23*23))
                         for _ in range(12)]
                require(len(set(seeds)) == 12 and all(seeds), 'bad extra seeds')
                referee = Examiner(axioms, dict(size=23, seeds=seeds))
                for m in totals:
                    totals[m] += referee.grade(lib['arms'][m])['new']
        shifted = {}
        for rate, totals in rate_tests.items():
            best = max(CONTROLS, key=totals.get)
            shifted[rate] = dict(totals=totals, best=best, gain=totals['auto']/totals[best]-1)
        result[fam] = dict(primitive_layers_3_to_6=levels, shifts=shifted, comparisons=comparisons)
    return result


if __name__ == '__main__':
    results = probe(OUT)
    dest = OUT/'stress.json'
    store(dest, results, dest.exists())
    for name, metrics in results.items():
        print(name, metrics)
