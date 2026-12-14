"""Post-run bound on coverage for any policy restricted to the sampled proposals."""
from pathlib import Path

from ..scaling.policy import require
from .experiment import ARMS, N, PRIMARY, SCALE, scores, summary
from .native import HERE
from .run import load, save, stream, validate


def upper(report):
    """Substitute perfect availability for the learner, preserving every control."""
    for p in SCALE:
        block = report[p]
        row = block['learned']
        for m in PRIMARY:
            n = row['cold_total'] + (row['repeat_total'] if m.startswith('joint') else 0)
            require(all(block[a][m] <= n for a in ARMS), 'more solves than attainable')
            row[m] = n
    return report


def bound(out):
    for stage in ('fit','test'):
        validate(out, stage)
    streams = [stream(out, tag) for tag in ('test','fit-times','test-times')]
    reports = [upper(scores(test, fit['times'], times['times']))
               for test,fit,times in zip(*streams, strict=True)]
    require(len(reports) == N, 'missing run')
    result = summary(reports)
    blocks = {}
    for p in SCALE:
        for m in PRIMARY:
            k = p+'_'+m
            arms = result[k]
            best = min(arms, key=lambda a: arms[a]['effect'])
            cap = result[p]['learned'][m]
            blocks[k] = dict(best=best, available=cap, solved=result[p][best][m],
                             blocked=[a for a in arms if not arms[a]['passed']],
                             effects=arms)
    return dict(comparisons=result['required'], impossible=result['required']-result['passed'],
                cells=blocks)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, nargs='?', default=HERE/'results')
    result = bound(dest := parser.parse_args().out)
    path = dest/'ceiling.json'
    if path.exists():
        require(result == load(path), 'ceiling drift')
    else:
        save(path, result)
    for name,z in result['cells'].items():
        print(name, z['best'], z['solved'], z['available'], z['effects'][z['best']], z['blocked'])
    print('Impossible comparisons', result['impossible'])
