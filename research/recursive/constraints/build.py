"""Enumerate all compatible 4+5 and 5+4 compositions before fitting."""
from ..codes.truth import REPS
from ..routing.catalogue import index, joins
from ..scaling.policy import canonical, require
from .domain import HERE, RESERVE, check, earlier
from .reference import rebuild, verify


def build():
    src, dst, _ = index()
    witnesses = {}
    n = 0
    for r in sorted(src):
        for t in sorted(dst):
            if REPS[r] == REPS[t]:
                continue
            for recipe in joins(8, r, t):
                n += 1
                _, proof = check(8, (r, t), recipe)
                if proof:
                    require(proof == rebuild(recipe) and verify((r, t), proof), 'bad table')
                    witnesses.setdefault((r, t), recipe)
    fresh = sorted(set(witnesses)-earlier())
    require(tuple(sorted({REPS[r] for r, t in fresh})) == RESERVE, 'reservation')
    held = sorted(p for p in witnesses if REPS[p[0]] not in RESERVE)
    cert = [[*p, witnesses[p]] for p in sorted(witnesses)]
    for name, data in [('bank', dict(held=held, transfer=fresh)), ('certificates', dict(joins=n, rows=cert))]:
        path = HERE/(name+'.json')
        if path.exists():
            require(canonical(data) == path.read_bytes(), 'bank drift')
        else:
            with path.open('xb') as fp:
                fp.write(canonical(data))
    print('joins', n, 'solvable pairs', len(witnesses), 'held pool', len(held), 'fresh', len(fresh))


if __name__ == '__main__':
    build()
