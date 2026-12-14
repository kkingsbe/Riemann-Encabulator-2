"""Optional single insertion. Preserve 7B's full-budget B sequence exactly."""
from collections import Counter
from random import Random

from ..credit.environment import panel
from ..credit.search import FLAT, survivors
from ..language.algebra import LIMIT, Vocabulary
from ..language.environment import CAP, bill, seed
from ..language.search import BASE, initial, mine, propose
from ..language.vm import evaluate
from ..library import digest, encode, require

ARMS = ('B', 'F', 'M', 'D')


def choice(pool, word, tape, work):
    # Replay B's actual edit site. A replacement/deletion names the affected byte.
    ordinary = propose(pool, FLAT, 'B', Random(tape), work)
    rng = Random(tape)
    parent = rng.choice(pool)
    mode = rng.randrange(4)
    if mode < 2:
        if mode == 0:
            source = rng.choice(pool)
            rng.randrange(len(source))
            rng.randint(1, 5)
        else:
            for _ in range(rng.randint(1, 5)):
                rng.randrange(224)
        at = rng.randrange(len(parent)+1)
    else:
        at = rng.randrange(len(parent))
    n = min(at, LIMIT-len(word))
    named = parent[:n]+word+parent[n:][:LIMIT-n-len(word)]
    work['insert'] += len(word)+len(named)+len(parent)
    return [ordinary, named]


class Search:
    def __init__(self, root, arm, cut=None):
        require(arm in ARMS, 'invalid policy')
        self.root, self.arm, self.cut = root, arm, cut
        self.pool = initial(root)
        self.lib = Vocabulary()
        self.controller = BASE.copy()
        self.call, self.round = None, 0

    def step(self, mask=None):
        self.round += 1
        g, root, arm = self.round, self.root, self.arm
        rows = panel(root, 'core', g)
        work = Counter()
        programs = self.pool.copy()
        for j in range(8):
            programs.append(propose(self.pool, FLAT, 'B', Random(seed(root, g, 'mutate', j)), work))
        probes = [seed(root, g, 'probe', j) for j in range(8)]
        pairs, scores, picks = [], [], []
        if self.call:
            word = self.lib.expand([self.call])
            pairs = [choice(self.pool, word, t, work) for t in probes[:4]]
            if arm in ('M', 'D'):
                credit = panel(root, 'credit', g)
                flat = [p for pair in pairs for p in pair]
                scores = evaluate(flat, credit)
                work['contrast'] = bill(flat, credit, scores)
            if mask is not None:
                require((arm == 'M' and 0 <= mask < 16) or
                        (arm == 'D' and mask == 0), 'illegal oracle')
                picks = [(mask >> i) & 1 for i in range(4)]
            elif arm == 'D':
                picks = [int(len(y['hits']) > len(x['hits'])) for x, y in zip(scores[::2], scores[1::2])]
            else:
                picks = [1]*4
            work['decision'] = 48 if scores else 4
            programs.extend(p[k] for p, k in zip(pairs, picks))
        else:
            require(mask is None, 'no choice')
            for t in probes[:4]:
                programs.append(propose(self.pool, FLAT, 'B', Random(t), work))
        if not scores:
            for t in probes[4:]:
                programs.append(propose(self.pool, FLAT, 'B', Random(t), work))
        results = evaluate(programs, rows)
        work['core'] = bill(programs, rows, results)
        work['rank'] = len(programs)*len(rows)
        proposals = mine(self.lib, programs[:16], results[:16], work)[:1] if arm != 'B' else []
        used, self.call = self.call, None
        admissions = []
        if proposals:
            b = proposals[0]
            body = b['body']
            key = digest(body)
            cut = self.cut == [g, key]
            if not cut:
                self.lib.admit(key, body)
                self.call = [key, b['occurrences'][0][2]]
                work['register'] = len(encode(body))+4*len(body['expansion'])
            admissions.append(dict(key=key, withdrawn=cut))
        self.pool = survivors(programs, results)
        require(len(programs)*12+len(scores)*6 == 240 and sum(work.values()) <= CAP, 'budget')
        return dict(generation=g, pool=self.pool, used=used, call=self.call, arms=pairs, scores=scores,
                    picks=picks, programs=programs, results=results, proposals=proposals,
                    admissions=admissions, before=BASE, after=BASE, charges=dict(work),
                    work=sum(work.values()))
