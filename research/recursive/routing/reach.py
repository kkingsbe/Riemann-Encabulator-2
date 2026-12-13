"""Preflight the full finite search space. No labels are provided to the learner."""
from collections import defaultdict
import gzip
import json

from ..codes.truth import REPS, RULES, verify
from ..library.tools import chains, expand, transfer
from ..scaling.bank import CATALOGUE, banks
from ..scaling.native import scan
from ..scaling.policy import canonical, digest, require
from .catalogue import HERE, SHAPES, composed, index, joins, lemmas, substitute


def save(name, data):
    p = HERE/name
    if p.exists():
        require(p.read_bytes() == canonical(data), name+' drift')
    else:
        with p.open('xb') as out:
            out.write(canonical(data))


def make_five():
    with gzip.open(CATALOGUE) as f:
        small = json.load(f)['catalogue']
    roots = sorted({f for k, f, _, _ in small if k == 4})
    origin = {}
    for f in roots:
        for j, g in enumerate(expand(4, f)):
            origin.setdefault(g, ['gate', f, j])
    laws = set(scan(5, sorted(origin)))
    for a, b, (_, h, r, s), ok in chains(5):
        if ok:
            origin.setdefault(h, ['compose', a, b])
            laws.add((h, r, s))
    return [[f, r, s, origin[f]] for f, r, s in sorted(laws) if verify(5, f, r, s)]


def enumerate_width(k):
    source, target, parents = index()
    gates = {}
    for f in sorted(parents):
        for j in range(5):
            for g in SHAPES[k]:
                gates.setdefault(substitute(f, j, k, g), (f, j, g))
    recipes = defaultdict(dict)
    for h, r, t in scan(k, sorted(gates)):
        verify(k, h, r, t)
        recipes[r, t].setdefault('gate', gates[h])
    count = 0
    for r in sorted(source):
        for t in sorted(target):
            if REPS[r] == REPS[t]:
                continue
            for i, j in joins(k, r, t):
                count += 1
                try:
                    verify(k, composed(i, j), r, t)
                except ValueError:
                    continue
                recipes[r, t].setdefault('compose', (i, j))
    c = {p for p in recipes if 'compose' in recipes[p]}
    g = {p for p in recipes if 'gate' in recipes[p]}
    return dict(families=sorted({REPS[r] for r, t in recipes}), pairs=len(recipes),
                gate_tables=len(gates), joins=count, gate_only=len(g-c),
                compose_only=len(c-g), both=len(c & g),
                witnesses=[[r, t, recipes[r, t]] for r, t in sorted(recipes)])


def build():
    save('five.json', make_five())
    result = {str(k): enumerate_width(k) for k in (6, 7)}
    save('reach.json', result)
    save('bank.json', {k: [v[:2] for v in group['witnesses']] for k, group in result.items()})
    for k, v in result.items():
        print(k, {key: val for key, val in v.items() if key != 'witnesses'})
    outside = set(transfer())
    print('Study 8 outside pairs now reachable', sum((r, s) in outside
          for r, s, _ in result['6']['witnesses']))


if __name__ == '__main__':
    build()
