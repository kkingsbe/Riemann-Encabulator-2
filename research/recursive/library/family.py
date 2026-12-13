"""Check the finite steps of the post-study classification in THEOREM.md."""
from itertools import product

from ..codes.truth import verify
from ..scaling.policy import require
from .native import HERE
from .run import stream
from .tools import expand

SOURCES = (158, 178, 182, 186, 190, 214, 222, 242, 246, 250, 254)


def coordinate(word):
    return int(any(word[:-2]) or word[-2:] == (0, 1))


def lookup(r, word):
    a, b, c = word
    return (r >> (4*a + 2*b + c)) & 1


def identity(k, r, word):
    updated = tuple(lookup(r, word[i:i+3]) for i in range(k))
    return coordinate(updated) == (coordinate(word[:-2]) | coordinate(word[2:]))


def check():
    # Necessary conditions from constant, single-bit and periodic words.
    survivors = []
    for r in range(256):
        b = [r >> i & 1 for i in range(8)]
        if (not b[0] and b[1] and b[4] and b[7] and (b[2] or b[5])
                and (b[3] or b[5] or b[6])):
            survivors.append(r)
    require(tuple(survivors) == SOURCES, 'necessity list')
    for r in SOURCES:
        for word in product((0, 1), repeat=7):
            require(identity(5, r, word), 'base failure')
        for a, b, c in product((0, 1), repeat=3):
            require(lookup(r, (a, b, c)) | b | c == a | b | c, 'induction failure')
    for k in range(5, 8):
        for r in SOURCES:
            if r != 250:
                verify(k, 2**(2**k)-14, r, 250)
        for target, x in enumerate((0, 1, 2, 8, 2**(k+1), 4, 2**k, 16)):
            bits = tuple(map(int, format(x, f'0{k+2}b')))
            triple = sum(coordinate(bits[j:j+k]) << (2-j) for j in range(3))
            require(triple == target, 'neighborhood witness')
    for k, counter in enumerate(('0100', '01000', '101100'), 2):
        require(not identity(k, 214, tuple(map(int, counter))), 'bad counterexample')


def lineage():
    root = HERE/'results'
    fit, test = (next(stream(root, stage)) for stage in ('fit', 'test'))
    a, b, c = (2**(2**k)-14 for k in range(4, 7))
    m = fit['methods']['growing']
    require(m['parent'] == a and m['best'] == b and m['accepted'], 'unexpected first run')
    require(fit['checkpoint']['victim'] == a and a not in fit['checkpoint']['initial'], 'old parent')
    require(expand(4, a)[14] == b and expand(5, b)[14] == c, 'derivation')
    require([186, 250] in dict(fit['checkpoint']['A'])[a] and [186, 250] in dict(m['B'])[b],
            'missing parental identity')
    require([101, c//2, 502] in {v: hits for v, _, hits in test['outcomes']['main']}[b],
            'missing success')
    from .experiment import problems
    from .run import load
    from ..scaling.policy import key
    seed = load(root/'test.json')['seed']
    row = problems(fit['groups']['main'], key(seed, 0))['main'][101]
    require(row[1:3] == (214, 250), 'wrong task')
    verify(6, c, *row[1:3])


if __name__ == '__main__':
    check()
    lineage()
    print('PASS', len(SOURCES), 'rules, 1,408 base words, 88 induction cases and run 0')
