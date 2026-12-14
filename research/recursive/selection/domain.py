"""A new width-ten generator, with no assessment calls during development."""
from functools import lru_cache
import json

from ..codes.truth import verify
from ..economy.domain import pairs_of_maps
from ..routing.catalogue import lemmas
from ..scaling.bank import expand
from ..scaling.native import scan
from ..scaling.policy import digest, require


def gates():
    # Every normalized ternary operation with all inputs essential.
    return [g for g in range(2, 256, 2) if all(
        any((g >> y ^ g >> (y ^ bit)) & 1 for y in range(8))
        for bit in (1, 2, 4))]


def generate():
    parents = {}
    roots = sorted({f for k, f, _, _ in lemmas() if k == 4})
    operations = gates()
    for f in roots:
        for pos in range(4):
            for g in operations:
                parents.setdefault(expand(f, pos, g, 3), (f, pos, g))
    six = sorted((6, f, r, t) for f, r, t in scan(6, sorted(parents)) if verify(6, f, r, t))
    five = sorted(law for law in lemmas() if law[0] == 5)
    laws = five + six
    pool = pairs_of_maps(laws, 10)
    return dict(roots=len(roots), gates=len(operations), tables=len(parents),
                laws=laws, recipes=[None]*len(five)+[parents[f] for _, f, r, t in six],
                statements=[[r, t, len(choices)] for (r, t), choices in pool.items()])


@lru_cache(None)
def transfer(path, checksum):
    data = json.loads(path.read_bytes())
    require(digest(data) == checksum, 'transfer bank drift')
    laws = data['laws']
    return laws, pairs_of_maps(laws, 10)


def check_premises(data):
    original = set(lemmas())
    roots = {f for k, f, _, _ in original if k == 4}
    for law, recipe in zip(data['laws'], data['recipes'], strict=True):
        k, table, r, t = law
        if k == 5:
            require(recipe is None and tuple(law) in original, 'missing width-five premise')
        else:
            f, pos, g = recipe
            require(k == 6 and f in roots and g in gates() and 0 <= pos < 4, 'bad gate')
            actual = 0
            for x in range(64):
                s = format(x, '06b')
                offset = 3-pos
                b = str(g >> int(s[offset:offset+3], 2) & 1)
                index = int(s[:offset]+b+s[offset+3:], 2)
                actual |= (f >> index & 1) << x
            require(actual == table, 'gate expansion')
        require(verify(k, table, r, t), 'premise identity')
