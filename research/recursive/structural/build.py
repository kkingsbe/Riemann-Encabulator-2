"""Preflight. Infer all admissible laws of double substitutions, without ranking."""
from ..codes.truth import REPS, verify
from ..routing.catalogue import index
from ..scaling.native import scan
from ..scaling.policy import canonical, require
from .domain import DOUBLE, HERE, double, statements


def save(name, obj):
    path = HERE/name
    if path.exists():
        require(path.read_bytes() == canonical(obj), 'domain drift')
    else:
        with path.open('xb') as out:
            out.write(canonical(obj))


def build():
    tables = {}
    for f in sorted(index()[2]):
        for params in DOUBLE:
            tables.setdefault(double(f, *params), (f, *params))
    print('Distinct tables', len(tables), flush=True)
    witnesses = {}
    ordered = sorted(tables)
    for j in range(0, len(ordered), 4096):
        for table, r, t in scan(7, ordered[j:j+4096]):
            if (r, t) not in witnesses and verify(7, table, r, t):
                witnesses[r, t] = tables[table]
    pairs = sorted(witnesses)
    old = set(statements('wide'))
    print('Pairs', len(pairs), 'families', len(set(REPS[r] for r, t in pairs)),
          'new', len(set(pairs)-old))
    save('double.json', pairs)
    save('proofs.json', dict(tables=len(tables), witnesses=[[r, t, witnesses[r, t]] for r, t in pairs]))


if __name__ == '__main__':
    build()
