"""Post-study finite cover certificate. No training or test records are used."""
from collections import defaultdict

from ..codes.truth import REPS, RULES, verify
from ..library.tools import transfer
from ..scaling.policy import digest, require
from .catalogue import HERE, composed, joins, lemmas
from .reference import reconstruct
from .run import load, save


def valid(f, r, t):
    try:
        return verify(6, f, r, t)
    except ValueError:
        return False


def certificate():
    catalogue = lemmas()
    candidates = defaultdict(list)
    attempts = 0
    for r in RULES:
        for t in RULES:
            if REPS[r] == REPS[t]:
                continue
            for i, j in joins(6, r, t):
                attempts += 1
                f = reconstruct(6, (i, j))
                require(f == composed(i, j), 'composition disagreement')
                if valid(f, r, t):
                    candidates[f].append((i, j))

    classes = defaultdict(list)
    for f in sorted(candidates):
        cover = tuple(p for p in transfer() if valid(f, *p))
        if cover:
            classes[cover].append(f)
    # Every useful candidate belongs to one disjoint class. A representative
    # from each suffices and one requirement per class proves necessity.
    union = [p for cover in classes for p in cover]
    require(sorted(union) == transfer(), 'coverage classes do not partition the panel')
    reps = []
    for cover, fs in sorted(classes.items()):
        possibilities = [(max(catalogue[i][0], catalogue[j][0]), f, i, j)
                         for f in fs for i, j in candidates[f]]
        width, f, i, j = min(possibilities)
        require(width == 4, 'selected proof needs a longer premise')
        reps.append(dict(table=f, inner=catalogue[i], outer=catalogue[j],
                         covers=cover, alternatives=len(fs)))
    return dict(attempts=attempts, candidates=len(candidates), pool=digest(sorted(candidates)),
                useful=sum(map(len, classes.values())), minimum=len(reps), representatives=reps)


if __name__ == '__main__':
    result = certificate()
    path = HERE/'results/cover.json'
    if path.exists():
        require(digest(load(path)) == digest(result), 'certificate drift')
    else:
        save(path, result)
    print('Certified minimum for the Study 8 outside panel', result['minimum'])
