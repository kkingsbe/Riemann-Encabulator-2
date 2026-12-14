"""Post-run lower and upper bounds for one strict extension of a saved suffix."""
from collections import defaultdict
import ctypes as ct
from hashlib import sha256

from ..conjectures.domain import leaves, read
from ..conjectures.run import evidence, record
from ..depth.audit import leaf, native
from ..scaling.policy import digest, require
from .cascade import chains, restore
from .domain import rules
from .reach import OUT, TARGETS, REPS


def partition(support):
    groups = sorted(set(tuple(sorted(v)) for v in support.values()))
    items = [key for group in groups for key in group]
    require(groups and all(len(x) == 3 for x in groups) and len(set(items)) == len(items),
            'not disjoint triples')
    return groups


def cover(out=OUT):
    results = read(out/'cascade.json')
    recipes = evidence(out/'recipes.json.gz')
    library, _ = restore(out)
    require(digest(recipes) == results['recipes'] and digest(library) == results['library'],
            'post-run binding')
    bank = library['bank']
    support = defaultdict(set)
    for path, key, fingerprint in recipes:
        r, *_, t = rules(path)
        width = sum(leaves()[i][0] for i in path)-3
        require(path[1:] in bank[key]['derivations'], 'suffix provenance')
        support[width, r, t, fingerprint].add(key)
    groups = partition(support)
    chosen = {g[0] for g in groups}
    needed = {tuple(sorted(v)): m for m, v in support.items()}
    premises = sorted({a for a, *_ in chains()})
    fn = native()
    found = {}
    attempts = 0
    for key in sorted(chosen):
        k, s, t, _ = bank[key]['statement']
        h = bytes.fromhex(bank[key]['table'])
        for i in premises:
            p, f, r, u = leaves()[i]
            if s != u or (REPS[r], REPS[t]) not in TARGETS:
                continue
            attempts += 1
            buf = ct.create_string_buffer(1 << (p+k-1))
            code = fn(p, leaf(p, f), k, h, r, t, buf)
            require(code in (0, 1, 2), 'invalid extension')
            if code == 0:
                m = (p+k-1, r, t, sha256(buf.raw).hexdigest())
                require(key in support.get(m, ()), 'unexpected output')
                found[m] = key
    require(found.keys() == support.keys(), 'incomplete cover')
    return dict(minimum=len(groups), recovered=len(found), joins=attempts,
                groups=[dict(alternatives=list(g), witness=list(needed[g]), chosen=g[0],
                             lost_if_removed=sum(v == g[0] for v in found.values()))
                        for g in groups])


if __name__ == '__main__':
    data = cover()
    record(OUT/'cover.json', data, (OUT/'cover.json').exists())
    print('Minimum library', data['minimum'], 'rechecked', data['recovered'], 'in', data['joins'])
