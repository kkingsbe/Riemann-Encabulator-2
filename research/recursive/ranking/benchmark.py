"""Isolated 25-call reference. Run only after the three-call records are sealed."""
import argparse
from collections import Counter
from pathlib import Path

from ..codes.truth import verify
from ..routing.policy import bank, construct, episodes, pairs, route, tail_win
from ..scaling.policy import digest, key, require
from .experiment import N
from .run import load, save, stream, validate


def compare(out):
    fit, test = (validate(out, phase) for phase in ('fit', 'test'))
    stats, evidence = Counter(), []
    six = set(bank()[6])
    for f, held in zip(stream(out, 'fit'), stream(out, 'test'), strict=True):
        require(f['i'] == held['i'], 'unpaired reference')
        seed = key(fit['seed'], f['i'])
        tuning, guard = [pairs(6, f['groups'][g]) for g in ('tune', 'guard')]
        raw = episodes(6, guard, key(seed, 'guard'), 4)
        require(digest(raw) == f['guard'], 'validation tape drift')
        spec = construct('combined', None, tuning, guard, [raw[j:j+4] for j in range(0, len(raw), 4)])
        stats['accepted'] += spec['accepted']
        records = []
        for k in (6, 7):
            for r, t, originals, *_ in held['panels'][str(k)]:
                tail = route('combined', None, spec['variant'], k, r, t)[1]
                if tail[0]:
                    verify(k, tail[1], r, t)
                records.append(tail)
                wins = sum(tail_win(x, tail) if spec['accepted'] else x[0] == 0 for x in originals)
                stats['main' if k == 6 else 'wide'] += wins
                if k == 7 and (r, t) not in six:
                    stats['new'] += wins
        evidence.append(digest([spec, records]))
    require(len(evidence) == N, 'incomplete reference')
    return dict(**stats, assessment=test['hash'], digest=digest(evidence))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    out = parser.parse_args().out
    result = compare(out)
    path = out/'reference25.json'
    if path.exists():
        require(load(path) == result, 'reference drift')
    else:
        save(path, result)
    print(result)
