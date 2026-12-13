"""String implementation of the local identity, independent of the fast evaluator."""
from functools import lru_cache

from ..codes.truth import REPS, RULES
from ..routing.catalogue import lemmas
from ..scaling.policy import require


def slide(f, p, text):
    return ''.join(str(f >> int(text[j:j+p], 2) & 1) for j in range(len(text)-p+1))


@lru_cache(50000)
def rebuild(recipe):
    if len(recipe) == 2:
        a, b = [lemmas()[i] for i in recipe]
        def read(text):
            return slide(b[1], b[0], slide(a[1], a[0], text))
    else:
        f, slot, g = recipe
        def read(text):
            i = 4-slot
            return slide(f, 5, text[:i]+slide(g, 4, text[i:i+4])+text[i+4:])
    return int(''.join(read(format(x, '08b')) for x in reversed(range(256))), 2)


@lru_cache(None)
def local(r):
    return tuple((word, slide(r, 3, word)) for word in (format(x, '010b') for x in range(1024)))


def residual(pair, table):
    r, t = pair
    require(r in RULES and t in RULES and REPS[r] != REPS[t], 'pair')
    require(0 <= table < 2**256 and table % 2 == 0, 'normalization')
    lookup = {format(i, '08b'): str(table >> i & 1) for i in range(256)}
    seen = set()
    wrong = 0
    for word, image in local(r):
        output = ''.join(lookup[word[j:j+8]] for j in range(3))
        seen.add(output)
        wrong += lookup[image] != str(t >> int(output, 2) & 1)
    absent = sum(all(lookup[w] == lookup[w[:j]+str(1-int(w[j]))+w[j+1:]] for w in lookup)
                 for j in (0, 7))
    return wrong+64*(8-len(seen)+absent)


@lru_cache(50000)
def verify(pair, table):
    require(residual(pair, table) == 0, 'invalid certificate')
    return True
