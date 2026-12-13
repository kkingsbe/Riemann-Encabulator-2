"""Development-only opportunity check using the first 16 training families."""
from itertools import combinations
import json

from ..codes.truth import REPS
from ..routing.policy import pairs, split
from ..scaling.policy import key, require
from .proposals import HERE, evaluate, label
from .ranker import fit, selector


def opportunity():
    families = split(key('8c dev', 0))['fit']
    tasks = pairs(6, families)
    results = []
    for variant in range(8):
        rows = [label(p, variant) for p in tasks]
        models = fit(tasks, rows, 0)
        fixed = models['fixed']
        adaptive = [evaluate(6, p, variant, selector('adaptive', models['adaptive'], 6, p))
                    for p in tasks]
        sets = [[j for j, z in enumerate(row) if z == 0] for row in rows]
        # Display cases with no common successful position across source families.
        i, j = next((i, j) for i, j in combinations(range(len(tasks)), 2)
                    if REPS[tasks[i][0]] != REPS[tasks[j][0]]
                    and sets[i] and sets[j] and set(sets[i]).isdisjoint(sets[j]))
        results.append(dict(variant=variant, head=sum(0 in row[:3] for row in rows),
                            fixed=fixed, optimal=sum(any(row[j] == 0 for j in fixed) for row in rows),
                            adaptive=sum(bool(z[1]) for z in adaptive),
                            oracle=sum(0 in row for row in rows),
                            examples=[[list(tasks[n]), sets[n]] for n in (i, j)]))
    require(max(x['oracle'] for x in results) > max(x['optimal'] for x in results), 'no room')
    return dict(families=families, pairs=len(tasks), menus=results)


if __name__ == '__main__':
    result = opportunity()
    path = HERE/'preflight.json'
    if path.exists():
        require(json.loads(path.read_bytes()) == result, 'preflight drift')
    else:
        with path.open('xb') as dest:
            dest.write((json.dumps(result, indent=2, sort_keys=True)+'\n').encode())
    for record in result['menus']:
        print(record)
