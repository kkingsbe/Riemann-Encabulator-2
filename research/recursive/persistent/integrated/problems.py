"""Research words and independent examinations. No grammar reaches the investigator."""
from math import prod
from random import Random

from ..library import digest, require

ALPHABET = 6
FAMILIES = ('linear', 'routes')
PRACTICE = (768, 1024, 1536, 2048, 2560, 3072)
LENGTHS = (2048, 3072, 4096)
MOD = 101
INF = 10**8
DIM = 5


def source(root, family):
    """Two independent constructions. Four hidden levels, no exposed boundaries."""
    require(family in FAMILIES, 'unknown construction')
    rng = Random(digest(['law',family,root]))
    levels = []
    for _ in range(4):
        radix = rng.choice([3,4])
        if family == 'linear':
            # A different permutation of the alphabet in each column.
            columns = [rng.sample(range(ALPHABET),ALPHABET) for _ in range(4)]
            lengths = rng.sample([3,4]*3,6)
        else:
            # A mixed-radix digit path on a hexagon. Digits rotate or reflect.
            offsets = rng.sample(range(6),radix)
            signs = rng.choices([-1,1],k=radix)
            columns = [[(s*x+b)%6 for x in range(6)] for s,b in zip(signs,offsets)]
            lengths = [radix]*6
        levels.append([bytes(x[:width]) for width,x in zip(lengths,zip(*columns))])
    return levels


def sample(levels, root, length):
    rng = Random(root)
    period = prod(min(map(len,layer)) for layer in levels)
    stream = bytes(rng.choices(range(ALPHABET),k=length//period+3))
    for layer in reversed(levels):
        stream = b''.join(layer[x] for x in stream)
    i = rng.randrange(period)
    return stream[i:i+length]


def practice(layers, root):
    return [sample(layers,digest([root,'study',i]),n) for i,n in enumerate(PRACTICE)]


def exam(layers, family, root, level):
    rng = Random(digest(['object',root,level]))
    if family=='linear':
        word = sample(layers,digest(['linear',root,level]),LENGTHS[level])
        def entry(i,j):
            return rng.randrange(MOD)
    else:
        # Build from random-access path indices instead of expanding the source.
        # A new path can start at a nonzero leaf in each independent fragment.
        def fragment(length):
            start = rng.randrange(100000)
            tops = {}
            result = bytearray()
            for i in range(start,start+length):
                index, digits = i, []
                for layer in layers:
                    index, digit = divmod(index,len(layer[0]))
                    digits.append(digit)
                if index not in tops:
                    tops[index] = rng.randrange(6)
                x = tops[index]
                for layer,digit in zip(reversed(layers),reversed(digits)):
                    x = layer[x][digit]
                result.append(x)
            return result
        n = LENGTHS[level]
        word = bytes(fragment(n//2)+fragment(n-n//2))
        def entry(i,j):
            if i==j or rng.random()<.44:
                return rng.randint(0,12)
            return INF
    operators = [[[entry(i,j) for j in range(DIM)] for i in range(DIM)]
                 for _ in range(ALPHABET)]
    return dict(family=family, word=word.hex(), operators=operators)


def crossing(layers, family, root):
    """Freeze the same instructions and change the algebra and input construction."""
    other = 'routes' if family=='linear' else 'linear'
    rng = Random(digest(['cross',root]))
    # Traverse independently selected subtrees left to right. No calls to sample().
    def walk(x, height):
        if height<0:
            yield x
        else:
            for y in layers[height][x]:
                yield from walk(y,height-1)
    out = bytearray()
    for part in (1001,1311,1784):
        tape = bytearray()
        while len(tape)<part+512:
            tape.extend(walk(rng.randrange(6),len(layers)-1))
        start = rng.randrange(512)
        out.extend(tape[start:start+part])
    def value(i,j):
        if other=='linear':
            return rng.randrange(MOD)
        if j in (i,(i+1)%DIM) or rng.random()<.35:
            return rng.randint(0,12)
        return INF
    return dict(family=other,word=out.hex(),
                operators=[[[value(i,j) for j in range(DIM)] for i in range(DIM)] for _ in range(6)])
