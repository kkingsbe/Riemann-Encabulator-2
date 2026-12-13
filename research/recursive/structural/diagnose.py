"""Post-run only. Split misses into those caused by menu membership and selection."""
from collections import Counter, defaultdict
from functools import lru_cache

from ..ranking.proposals import hit
from ..scaling.policy import require
from .checker import query
from .domain import HERE, candidates, statements
from .policy import ARMS
from .run import load, save, stream, validate


@lru_cache(None)
def winners(panel, pair, v):
    k = 6 if panel == 'main' else 7
    return tuple(j for j, z in enumerate(candidates(panel, pair, v)) if query(k, pair, z)[1])


def diagnose(out):
    for phase in ('fit', 'test'):
        validate(out, phase)
    groups = defaultdict(Counter)
    details = defaultdict(Counter)
    six = set(statements('main'))
    for fit, test in zip(stream(out, 'fit'), stream(out, 'test'), strict=True):
        v = fit['methods']['structural']['spec'][0]
        require(all(test['deployed']), 'diagnostic assumes universal deployment')
        for panel, rows in test['panels'].items():
            for r, t, tapes, outputs, _ in rows:
                pair = r, t
                feasible = winners(panel, pair, v)
                choices = candidates(panel, pair, v)
                learned = outputs[0]
                combined = outputs[ARMS.index('combined')]
                first_three = any(j < 3 for j in feasible)
                comp = any(len(choices[j]) == 2 for j in feasible)
                selected = bool(learned[1])
                require(selected == any(j in feasible for j, _ in learned[0]), 'solution mismatch')
                # On tapes won by the unmodified prefix all tool choices tie.
                exposed = sum(not hit(x, [[], 0]) for x in tapes)
                solved = sum(hit(x, learned) for x in tapes)
                original = sum(hit(x, combined) for x in tapes)
                pinned = len(tapes) - exposed*int(not first_three)
                counts = dict(tasks=1, reachable=int(bool(feasible)), with_composition=int(comp),
                              prefix_hit=int(first_three), tool_hit=int(selected),
                              reachable_missed=int(bool(feasible) and not selected),
                              composition_missed=int(comp and not selected),
                              episodes=len(tapes), solved=solved, combined=original,
                              same_menu_prefix=pinned, ceiling=len(tapes)-exposed*int(not feasible),
                              lost_to_prefix=max(pinned-solved, 0), gained_on_prefix=max(solved-pinned, 0))
                groups[panel].update(counts)
                if panel == 'wide':
                    bucket = 'shared' if pair in six else 'new'
                    groups[bucket].update(counts)
                    if bucket == 'new':
                        details[pair].update(counts)
    return dict(panels=dict(groups), new_pairs=[[r, t, d] for (r, t), d in sorted(details.items())])


if __name__ == '__main__':
    dest = HERE/'results'
    result = diagnose(dest)
    path = dest/'diagnosis.json'
    if path.exists():
        require(load(path) == result, 'diagnosis drift')
    else:
        save(path, result)
    for panel, data in result['panels'].items():
        print(panel, dict(data))
    print('Largest new-pair deficits against first three on same menu')
    for r, t, data in sorted(result['new_pairs'], key=lambda x: x[2]['solved']-x[2]['same_menu_prefix'])[:5]:
        print(r, t, dict(data))
