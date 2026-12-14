"""One generation of fixed, variable, cumulative or recursive program search."""
from collections import Counter
from random import Random

from ..library import digest, encode, require
from ...discovery.independent import draws
from .algebra import LIMIT, Vocabulary, rotate
from .checker import check_occurrences
from .environment import ARMS, CAP, ROUNDS, bill, seed, training
from .vm import apply, evaluate

KEEP, MUTANTS, PROBES, ADMIT = 4, 8, 8, 2
BASE = [2]  # Read the coverage mask. Break ties in slate order.


def initial(root):
    rng = Random(seed(root, 'initial'))
    pool = []
    while len(pool) < KEEP:
        code = [0]+[rng.randrange(224) for _ in range(rng.randint(2, 6))]
        rng.shuffle(code)
        if code not in pool:
            pool.append(code)
    return pool


def merit(row):
    return -len(row['hits']), row['loss']


def splice(code, word, rng):
    i = rng.randrange(len(code)+1)
    # Keep the inserted operation intact. Remove excess from the old tail.
    n = min(i, LIMIT-len(word))
    return code[:n]+word+code[i:][:LIMIT-n-len(word)]


def propose(pool, lib, arm, rng, work):
    parent = rng.choice(pool).copy()
    mode = rng.randrange(4)
    if arm == 'A':
        parent[rng.randrange(8)] = rng.randrange(256)
    elif mode in (0, 1):
        if lib.images:
            key = rng.choice(list(lib.images))
            word = lib.images[key][rng.randrange(4)]
            work['calls'] += 1
        elif mode == 0:
            source = rng.choice(pool)
            start = rng.randrange(len(source))
            word = source[start:start+rng.randint(1, 5)]
        else:
            word = [rng.randrange(224) for _ in range(rng.randint(1, 5))]
        parent = splice(parent, word, rng)
        work['expand'] += len(word)
    elif mode == 2 and len(parent) > 1:
        del parent[rng.randrange(len(parent))]
    else:
        parent[rng.randrange(len(parent))] = rng.randrange(224)
    work['edits'] += len(parent)
    return parent


def mine(lib, programs, results, work):
    """Canonicalize register names in repeated substrings of successful programs."""
    blocks = {}
    seen = set()
    for i in sorted(range(len(programs)), key=lambda i: merit(results[i])):
        p = programs[i]
        if not results[i]['hits'] or tuple(p) in seen:
            continue
        seen.add(tuple(p))
        tokens = lib.parse(p)
        work['parse'] += len(p)*(len(p)+1)//2
        start = 0
        for j, token in enumerate(tokens):
            for width in (2, 3):
                phrase = tokens[j:j+width]
                if len(phrase) != width:
                    continue
                body, binding = lib.definition(phrase)
                code = tuple(body['expansion'])
                work['abstract'] += 2*len(code)+width
                if code in lib.index or any(x >= 224 for x in code):
                    continue
                group = blocks.setdefault(code, dict(body=body, occurrences=[]))
                if not group['occurrences'] or group['occurrences'][-1][0] != i:
                    group['occurrences'].append([i, start, binding])
            start += len(lib.expand([token]))
    proposals = [x for x in blocks.values() if len(x['occurrences']) >= 2]
    proposals.sort(key=lambda b: (-len(b['occurrences']), -len(b['body']['expansion']),
                                  digest(b['body'])))
    for b in proposals[:PROBES]:
        check_occurrences(b, programs, results, lib.records)
        work['proof'] += len(b['occurrences'])*len(b['body']['expansion'])
    return proposals[:PROBES]


def make_slate(proposals, data, root, g):
    """Four bit sets of candidates. No probe results are available here."""
    count = len(proposals)
    if not count:
        return None
    signals = []
    for b in proposals:
        examples = [data[i] for i, _, _ in b['occurrences']]
        coverage = len(examples)
        width = len(b['body']['expansion'])
        nested = sum(type(x) is list for x in b['body']['tokens'])
        signals.append([coverage, sum(len(v['hits']) for v in examples),
                        (width-1)*coverage, nested])
    masks = []
    for j in range(4):
        top = sorted(range(count), key=lambda i: -signals[i][j])[:ADMIT]
        masks.append(sum(1 << i for i in top))
    return dict(masks=masks, count=count, seed=seed(root, g, 'selector'), generation=g)


def choose(code, slate):
    """The solver VM can also transform a slate of possible new instructions."""
    g, n = slate['generation'], slate['count']
    selected = apply(code, slate['masks'], n, g-1, g-1, ROUNDS, draws(slate['seed']))
    return sorted(range(n), key=lambda i: (not bool(selected & (1 << i)), i))[:ADMIT]


def utility(code, history, work):
    gains = Counter()
    for slate in history:
        work['meta'] += len(code)+slate['count']
        for i in choose(code, slate):
            reward = slate['scores'][i]
            gains['hits'] += reward[0]
            gains['loss'] += reward[1]
    return [gains['hits'], -gains['loss']]


def challenge(lib, incumbent, history, rng, work):
    """Build an executable successor selector out of the current vocabulary."""
    current = lib.expand(incumbent)
    score = utility(current, history, work)
    winner, high = incumbent, score
    keys = list(lib.images)
    if keys:
        for i in range(8):
            key = rng.choice(keys)
            call = [key, rng.randrange(4)]
            candidate = ([call] if i % 3 == 0 else
                         incumbent+[call] if i % 3 == 1 else [call]+incumbent)
            if sum(1 if type(t) is int else len(lib.images[t[0]][0]) for t in candidate) > LIMIT:
                continue
            code = lib.expand(candidate)
            value = utility(code, history, work)
            if value > high:
                winner, high = candidate, value
    return winner, score, high


class Search:
    def __init__(self, root, arm, cut=None):
        require(arm in ARMS, 'invalid architecture')
        self.lib = Vocabulary()
        self.controller = BASE.copy()
        self.history = []
        self.pool = initial(root)
        if arm == 'A':
            self.pool = [p+[224]*(8-len(p)) for p in self.pool]
        self.root, self.arm, self.cut = root, arm, cut
        self.round = 0

    def step(self):
        self.round += 1
        g, root, arm, lib = self.round, self.root, self.arm, self.lib
        rows = training(root, g)
        work = Counter()
        programs = self.pool.copy()
        for i in range(MUTANTS):
            programs.append(propose(self.pool, lib, arm, Random(seed(root, g, 'mutate', i)), work))
        results = evaluate(programs, rows)
        work['base'] = bill(programs, rows, results)
        best = programs[min(range(len(programs)), key=lambda j: merit(results[j]))]
        proposals = mine(lib, programs, results, work) if arm in 'CD' else []
        slate = make_slate(proposals, results, root, g)
        before = self.controller
        picks = choose(lib.expand(before), slate) if slate else []
        frozen = choose(BASE, slate) if slate else []
        if slate:
            work['selection'] += len(lib.expand(before))+slate['count']
        probes = []
        for i in range(PROBES):
            rng = Random(seed(root, g, 'probe', i))
            if i < len(proposals):
                code = proposals[i]['body']['expansion']
                shift = rng.randrange(4)
                probes.append(splice(best, [rotate(b, shift) for b in code], rng))
                work['expand'] += len(code)
            else:
                probes.append(propose(self.pool, lib, arm, rng, work))
        response = evaluate(probes, rows)
        work['probes'] = bill(probes, rows, response)
        admissions = []
        for i in sorted(picks):
            if not response[i]['hits']:
                continue
            body = proposals[i]['body']
            key = digest(body)
            work['registration'] += len(encode(body))+4*len(body['expansion'])
            cut = self.cut == [g, key]
            if not cut:
                lib.admit(key, body)
            admissions.append(dict(key=key, index=i, withdrawn=cut))
        candidate, old, new = before, [0, 0], [0, 0]
        if slate:
            slate['scores'] = [[len(r['hits']), r['loss']] for r in response[:len(proposals)]]
            self.history.append(slate)
            self.history = self.history[-ROUNDS:]
            # C pays for the same challenger tournament as D but never installs it.
            candidate, old, new = challenge(lib, before, self.history, Random(seed(root, g, 'edit')), work)
            if arm == 'D' and new > old:
                self.controller = candidate
        programs.extend(probes)
        results.extend(response)
        ranked = sorted(range(len(programs)), key=lambda i: merit(results[i]))
        pool = list(dict.fromkeys(tuple(programs[i]) for i in ranked))[:KEEP]
        self.pool = [list(p) for p in pool+[pool[0]]*(KEEP-len(pool))]
        work['rank'] += len(programs)*len(rows)+len(proposals)*8
        require(sum(work.values()) <= CAP, 'generation budget exceeded')
        return dict(generation=g, tasks=digest(rows), programs=programs, results=results,
                    proposals=proposals, slate=slate, picks=picks, frozen=frozen,
                    admissions=admissions, before=before, after=self.controller, challenger=candidate,
                    old=old, new=new, pool=self.pool, vocabulary=digest(lib.export()),
                    charges=dict(work), work=sum(work.values()))
