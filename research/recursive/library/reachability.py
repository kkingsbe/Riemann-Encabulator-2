"""Post-study finite check using a bit per candidate, without the C++ scanner."""
from functools import reduce
from operator import or_

import numpy as np

from ..codes.truth import REPS, RULES, verify
from ..scaling.bank import banks
from ..scaling.policy import digest, require
from .native import HERE
from .reference import substitute
from .run import load, save
from .tools import RESERVED, chains, transfer


class Tables:
    """Bit i of column j is the value of truth table i on input j."""

    def __init__(self, k, fs):
        self.k, self.fs = k, fs
        self.mask = (1 << len(fs))-1
        words = np.asarray(fs, dtype=np.uint64)
        n = 2**k
        col = self.col = [int.from_bytes(np.packbits((words >> j & 1).astype('u1'),
                                                    bitorder='little').tobytes(), 'little')
                          for j in range(n)]
        valid = self.mask ^ col[0]
        for end in (1, n//2):
            valid &= reduce(or_, (col[j] ^ col[j ^ end] for j in range(n)))
        self.essential = valid
        self.groups = []
        reached = [0]*8
        for x in range(4*n):
            masks = [self.mask]
            for shift in (2, 1, 0):
                v = col[(x >> shift) % n]
                masks = [m & b for m in masks for b in (~v, v)]
            self.groups.append(masks)
            for t, group in enumerate(masks):
                reached[t] |= group
        for m in reached:
            valid &= m
        self.valid = valid

    def image(self, r, x):
        bits = format(x, f'0{self.k+2}b')
        y = ''.join(str((r >> int(bits[j:j+3], 2)) & 1) for j in range(self.k))
        return self.col[int(y, 2)]

    def sources(self, r):
        # Infer the unknown eight target bits. Reject if either value conflicts.
        ones, zeros = [0]*8, [0]*8
        good = self.valid
        for x, groups in enumerate(self.groups):
            image = self.image(r, x)
            for t, m in enumerate(groups):
                ones[t] |= m & image
                zeros[t] |= m & ~image
                good &= ~(ones[t] & zeros[t])
            if not good:
                return
        while good:
            bit = good & -good
            s = sum((1 << t) for t in range(8) if ones[t] & bit)
            if s in RULES and REPS[r] != REPS[s]:
                f = self.fs[bit.bit_length()-1]
                verify(self.k, f, r, s)
                yield f
            good ^= bit

    def matches(self, r, s):
        good = self.valid
        for x, groups in enumerate(self.groups):
            target = reduce(or_, (groups[j] for j in range(8) if s >> j & 1), 0)
            good &= ~(self.image(r, x) ^ target)
            if not good:
                break
        if good:
            verify(self.k, self.fs[(good & -good).bit_length()-1], r, s)
        return good.bit_count()


def check():
    normalized = Tables(4, list(range(0, 65536, 2)))
    roots = sorted({f for r in RULES for f in normalized.sources(r)})
    b = sorted({g for f in roots for g in substitute(4, f)})
    c = sorted({h for g in b for h in substitute(5, g)})
    outputs = Tables(6, c)
    main = sorted(pair for j, pairs in banks()[1][6].items() if j not in RESERVED for pair in pairs)
    outside = transfer()
    # Independent positive control. Every held statement has a composition witness.
    direct = Tables(6, sorted({row[2][1] for row in chains(6) if row[-1]}))
    require(all(direct.matches(*p) for p in outside), 'missing transfer witness')
    return dict(normalized=len(normalized.fs), essential=normalized.essential.bit_count(),
                roots=len(roots), intermediates=len(b), outputs=len(c), outputs_hash=digest(c),
                main=[[r, s, outputs.matches(r, s)] for r, s in main],
                transfer=[[r, s, outputs.matches(r, s)] for r, s in outside])


if __name__ == '__main__':
    result = check()
    path = HERE/'results/reachability.json'
    if path.exists():
        require(load(path) == result, 'reachability drift')
    else:
        save(path, result)
    print({k: v if not isinstance(v, list) else (sum(bool(z) for _, _, z in v), len(v))
           for k, v in result.items()})
