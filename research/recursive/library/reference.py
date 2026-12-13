"""String substitution and a scalar trajectory independent of the C++ optimizer."""
from functools import lru_cache

from ..discovery.independent import draws, instruction, loss
from ..scaling.policy import EXPERT


@lru_cache(2000)
def substitute(k, f):
    result = []
    for j in reversed(range(k)):
        for gate in (lambda a, b: (1-a)*b, lambda a, b: a*(1-b),
                     lambda a, b: a ^ b, lambda a, b: a*b, lambda a, b: a | b):
            h = 0
            for x in range(2**(k+1)):
                word = format(x, f'0{k+1}b')
                y = word[:j]+str(gate(*map(int, word[j:j+2])))+word[j+2:]
                h |= (f >> int(y, 2) & 1) << x
            result.append(h)
    return tuple(result)


# Same stable tie convention as Study 5's scalar solve, with final substitution.
def independent(row, f):
    k, r, s, seed, n = row
    bits = (1<<k)-1
    proposals = [v >> 1 for v in substitute(k-1, f)] if f else []
    rng = draws(seed)
    elite = {}

    def add(word):
        elite[word] = loss(k, r, s, word)
        if len(elite)>4:
            loser = sorted(elite, key=elite.get)[-1]
            del elite[loser]

    for _ in range(4):
        add(next(rng)%(1<<bits))
    first = 0 if min(elite.values()) else 4
    age = 0
    for t in range(n-4):
        ranked = sorted(elite, key=elite.get)
        best = elite[ranked[0]]
        pool = ranked+[ranked[0]]*(4-len(ranked))
        proposal = instruction(EXPERT, pool, bits, age, t, n-4, rng)
        add(proposals[t-483] if f and t>=483 else proposal)
        score = min(elite.values())
        age = age+1 if score>=best else 0
        if not score and not first:
            first = t+5
    winner = min(elite, key=elite.get)
    return [elite[winner], winner, first]
