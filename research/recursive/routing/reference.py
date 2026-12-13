"""Independent scalar solver and string-based reconstruction of both routes."""
from functools import lru_cache

from ..discovery.independent import draws, loss, mix, solve
from ..scaling.policy import EXPERT
from .catalogue import lemmas


def trajectory(k, r, t, seed):
    if k == 6:
        value, word, first = solve(EXPERT, (6, r, t, seed, 512))
        return [value, 2*word, first]
    if k != 7:
        raise ValueError('width')
    rng = draws(seed)
    pool = {}
    first = 0
    for j in range(512):
        if j < 4:
            word = next(rng) + ((next(rng)//2) << 64)
        else:
            rank = sorted(pool, key=pool.get)
            rank += [rank[0]]*(4-len(rank))
            coin, noise, q, high = (next(rng) for _ in range(4))
            other = rank[1 + (mix(q) >> 32) % 3]
            # Choose each bit from the best parent or the sampled runner-up.
            mask = mix(noise) + (mix(high) << 64)
            word = other ^ ((other ^ rank[0]) & mask)
            pos = mix(mix(noise)+1)
            word ^= 1 << (pos % 127)
            if (coin >> 16) % 256 < 64:
                word ^= 1 << (mix(pos+2) % 127)
        pool[word] = loss(k, r, t, word)
        if len(pool) > 4:
            del pool[sorted(pool, key=pool.get)[-1]]
        if not first and not min(pool.values()):
            first = max(4, j+1)
    winner = min(pool, key=pool.get)
    return [pool[winner], 2*winner, first]


@lru_cache(50000)
def reconstruct(k, recipe):
    if len(recipe) == 2:
        a, b = [lemmas()[i] for i in recipe]
        def read(word):
            bits = ''.join(str(a[1] >> int(word[j:j+a[0]], 2) & 1) for j in range(b[0]))
            return b[1] >> int(bits, 2) & 1
    else:
        f, slot, g = recipe
        start = 4-slot
        def read(word):
            bit = (g >> int(word[start:k-slot], 2)) & 1
            bits = word[:start]+str(bit)+word[k-slot:]
            return f >> int(bits, 2) & 1
    return sum(read(format(i, f'0{k}b')) << i for i in range(2**k))
