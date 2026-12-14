"""External evaluator. Takes only trusted axioms, inert papers and unseen boards.

No dependency on the investigator, practice simulator, or its proof kernel.
"""
from random import Random


def check(condition, message):
    if not condition:
        raise ValueError(message)


def examination(key, side=17, count=12):
    rng = Random(key)
    seeds = []
    while len(seeds) < count:
        rate = rng.choice((9, 12, 15, 18))
        value = sum((rng.randrange(100) < rate) << j for j in range(side*side))
        if value and value not in seeds:
            seeds.append(value)
    return dict(size=side, seeds=seeds)


def certify(axioms, papers):
    """Resolve proof lines backwards until only the declared leaves remain."""
    check(type(papers) is list and len(papers) <= 10, 'publication limit')
    book = [frozenset(map(tuple, a)) for a in axioms]
    depths = [0]*len(book)
    for item in papers:
        check(type(item) is dict and set(item) == {'if', 'proof'}, 'malformed theorem')
        rule = item['if']
        check(type(rule) is list and 1 <= len(rule) <= 5, 'invalid arity')
        for p in rule:
            check(type(p) is list and len(p) == 2 and all(type(v) is int for v in p),
                  'invalid location')
        cond = frozenset(map(tuple, rule))
        check(len(cond) == len(rule) and (0, 0) not in cond and not any(r <= cond for r in book),
              'redundant claim')
        proof = item['proof']
        check(type(proof) is list and 2 <= len(proof) <= 6, 'proof budget')
        leaves, used, height = {(0, 0)}, set(), 0
        for line in reversed(proof):
            check(type(line) is list and len(line) == 3 and all(type(v) is int for v in line),
                  'invalid proof line')
            j, x, y = line
            check(0 <= j < len(book) and (x, y) in leaves and (x, y) not in used,
                  'invalid proof dependency')
            height = max(height, 1+depths[j])
            leaves.remove((x, y))
            used.add((x, y))
            leaves.update((x+i, y+k) for i, k in book[j])
        check(leaves == cond and not used & cond, 'hypotheses differ from proof')
        book.append(cond)
        depths.append(height)
    return book, depths[len(axioms):]


class Examiner:
    """One integer per row, interleaving boards by column. No practice bit layout."""
    def __init__(self, axioms, tasks):
        self.axioms = axioms
        self.base, _ = certify(axioms, [])
        self.side, self.count = n, t = tasks['size'], len(tasks['seeds'])
        self.start = [sum(1 << (c*t+i) for i, board in enumerate(tasks['seeds'])
                          for c in range(n) if board >> (r*n+c) & 1) for r in range(n)]
        self.first = self.apply(self.start, self.base)
        self.second = self.apply(self.first, self.base)
        self.closed = self.second
        while True:
            nxt = self.apply(self.closed, self.base)
            if nxt == self.closed:
                break
            self.closed = nxt
        self.room = sum((a ^ b).bit_count() for a, b in zip(self.closed, self.second))

    def apply(self, rows, rules):
        n, t = self.side, self.count
        full = (1 << (t*n))-1
        ans = rows.copy()
        columns = {0:rows}
        for pattern in rules:
            passed = [full]*n
            for r, c in pattern:
                c = c % n
                if c not in columns:
                    columns[c] = [((v >> (c*t)) | (v << ((n-c)*t))) & full for v in rows]
                x = columns[c]
                passed = [mask & x[(j+r) % n] for j, mask in enumerate(passed)]
            ans = [old | more for old, more in zip(ans, passed)]
        return ans

    def grade(self, papers):
        book, depths = certify(self.axioms, papers)
        first, last = self.first, self.second
        curve = []
        for p in range(len(self.base), len(book)):
            inc = self.apply(self.start, [book[p]])
            first = [a | b for a, b in zip(first, inc)]
            answer = self.apply(first, book[:p+1])
            check(all(not (a & ~b or b & ~c) for a, b, c in zip(last, answer, self.closed)),
                  'invalid consequence')
            curve.append(sum((a ^ b).bit_count() for a, b in zip(self.second, answer)))
            last = answer
        extra = [a ^ b for a, b in zip(self.second, last)]
        return dict(curve=curve, depths=depths, new=sum(x.bit_count() for x in extra),
                    useful=sum(x > y for x, y in zip(curve, [0]+curve)), extra=extra)
