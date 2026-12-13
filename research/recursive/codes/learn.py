"""A learned four-bit coordinate is also a Boolean operator on other coordinates."""
from functools import lru_cache
from hashlib import sha256
import json
from random import Random

from truth import FAMILIES, REPS, RULES, HERE, scan, valid, verify

CONFIG = json.loads((HERE/'protocol.json').read_text())
N = CONFIG['library']
STEPS = CONFIG['generations']
ARMS = ('recursive', 'fixed', 'mutation', 'restart')
OPS = (2, 4, 6, 8, 14)  # directed differences, XOR, AND, OR
RAW = (0xff00, 0xf0f0, 0xcccc, 0xaaaa)


def canonical(x):
    return (json.dumps(x, sort_keys=True, separators=(',', ':'))+'\n').encode()


def digest(x):
    return sha256(x).hexdigest()


def key(*args):
    return int(digest(canonical(args))[:16], 16)


def full(f):
    return valid(4, f) and all(any(((f >> x) ^ (f >> (x ^ m))) & 1
                                   for x in range(16)) for m in (2, 4))


@lru_cache(None)
def universe():
    return tuple(f for f in range(2, 65536, 2) if full(f))


def compose4(b, args, width=4):
    """Simultaneous substitution using the truth table b as a decision tree."""
    n = (1 << (1 << width))-1
    def sub(bits, xs):
        if not xs:
            return n if bits & 1 else 0
        return ((~xs[0] & sub(bits, xs[1:])) |
                (xs[0] & sub(bits >> (1 << (len(xs)-1)), xs[1:])))
    return sub(b, args) & n


def split(i):
    rng = Random(key(CONFIG['seed'], 'split', i))
    train = set(rng.sample(FAMILIES, CONFIG['fit_families']))
    return tuple(r for r in RULES if REPS[r] in train), tuple(r for r in RULES if REPS[r] not in train)


def evaluate(fs, rules):
    hits = {}
    for f, laws in zip(fs, scan(4, fs, rules), strict=True):
        for r, s in laws:
            verify(4, f, r, s)
        hits[f] = laws
    return hits


def choose(hits):
    """Greedy marginal source coverage, link coverage, then total versatility."""
    covered, links = set(), set()
    eligible = {f: {(REPS[r], REPS[s]) for r, s in laws} for f, laws in hits.items() if laws}
    families = {f: {r for r, s in pairs} for f, pairs in eligible.items()}
    chosen = []
    for _ in range(N):
        if not eligible:
            raise ValueError('not enough verified coordinates in warm start')
        # Dict order favors incumbents. No access to test data.
        f = max(eligible, key=lambda a: (len(families[a]-covered),
                                        len(eligible[a]-links), len(eligible[a]),
                                        len(hits[a])))
        chosen.append(f)
        covered.update(families[f])
        links.update(eligible.pop(f))
    return chosen


def proposals(arm, bank, start, seed):
    # We charge every distinct novel table tested on the development rules.
    rng = Random(seed)
    used = set(bank)
    new = {}
    attempts = 0
    while len(new) < CONFIG['batch']:
        attempts += 1
        if attempts > 100000:
            raise RuntimeError('failed to fill batch')
        a = rng.choice(bank)
        slot = rng.randrange(4)
        b = rng.choice(bank if arm == 'recursive' else start)
        # Exact single-slot substitution, or a point mutation for exploration.
        bit = 1 << rng.randrange(1, 16)
        coin = rng.randrange(4)
        draw = rng.choice(universe())
        if arm == 'restart':
            f, recipe = draw, ['random']
        elif arm == 'mutation' or coin == 0:
            f, recipe = a ^ bit, ['flip', a, bit]
            if arm == 'mutation' and coin in (2, 3):
                second = 1 << rng.randrange(1, 16)
                f ^= second
                recipe[2] ^= second
        else:
            args = list(RAW)
            args[slot] = a
            f, recipe = compose4(b, args), ['substitute', a, b, slot]
        if full(f) and f not in used:
            used.add(f)
            new[f] = recipe
    return new, attempts


def descendants(fs, rules):
    # Same 20 probes for every code, including the ones failing admission.
    deck5 = [(j,a) for j in range(4) for a in OPS]
    expanded = [lift(f, j, a, 2) for f in fs for j,a in deck5]
    laws = scan(5, expanded, rules)
    result = {}
    for i, f in enumerate(fs):
        batch = laws[i*20:(i+1)*20]
        for idx, proof in enumerate(batch):
            for r,s in proof:
                verify(5, expanded[i*20+idx], r, s)
        result[f] = [(k, r, s) for k, proof in enumerate(batch) for r,s in proof]
    return result


def select(fs, hits, children):
    eligible = [f for f in fs if hits[f]]
    links = {f: {(REPS[r], REPS[s]) for _,r,s in children[f]} for f in eligible}
    tasks = {f: {r for r,s in links[f]} for f in eligible}
    seen, edges = set(), set()
    chosen = []
    for _ in range(N):
        f = max(eligible, key=lambda v: (len(tasks[v]-seen), len(links[v]-edges),
                    len(links[v]), len(children[v]), len(hits[v])))
        seen.update(tasks[f])
        edges.update(links[f])
        chosen.append(f)
        eligible.remove(f)
    return chosen


def fit_one(i):
    train, _ = split(i)
    rng = Random(key(CONFIG['seed'], 'start', i))
    boot = rng.sample(universe(), CONFIG['warmup'])
    hits = evaluate(boot, train)
    start = choose(hits)
    result = dict(i=i, train=train, start=start, warm_hits={f:v for f,v in hits.items() if v},
                  histories={})
    for arm in ARMS:
        bank = start
        steps = []
        for g in range(1, STEPS+1):
            new, attempts = proposals(arm, bank, start, key(CONFIG['seed'], 'train', i, g))
            fresh = evaluate(list(new), train)
            hits.update(fresh)
            all_fs = bank + list(new)
            children = descendants(all_fs, train)
            bank = select(all_fs, hits, children)
            steps.append(dict(bank=bank, tries=attempts, batch=digest(canonical(new)),
                              downstream=digest(canonical(children)),
                              coverage=len({REPS[r] for f in bank for _,r,s in children[f]}),
                              found=[[f, new[f], fresh[f]] for f in new if fresh[f]]))
        result['histories'][arm] = steps
    if result['histories']['recursive'][0] != result['histories']['fixed'][0]:
        raise RuntimeError('unequal first step')
    return result


def bank_at(run, arm, g):
    return run['histories'][arm][g-1]['bank'] if g else run['start']


@lru_cache(maxsize=32768)
def lift(b, slot, a, size):
    """Replace argument slot of b by a on a fresh contiguous block of size bits."""
    width = size+3
    low = 3-slot
    def at(x):
        letter = (a >> ((x >> low) & ((1 << size)-1))) & 1
        idx = ((x >> (low+size)) << (low+1)) | (letter << low) | (x & ((1 << low)-1))
        return (b >> idx) & 1
    return sum(at(x) << x for x in range(1 << width))


@lru_cache(None)
def shapes(size):
    """All left or right bracketings of contiguous blocks under five binary gates."""
    if size == 1:
        return (2,)
    out = set()
    for left in range(1, size):
        right = size-left
        for p in shapes(left):
            for q in shapes(right):
                for gate in OPS:
                    values = [((p >> (x >> right) & 1) << 1) |
                              ((q >> (x % (1 << right))) & 1) for x in range(1 << size)]
                    out.add(sum(((gate >> v) & 1) << x for x, v in enumerate(values)))
    return tuple(sorted(out))


def deck(seed, width):
    return Random(seed).sample([(j,a) for j in range(4) for a in shapes(width-3)],
                               CONFIG['cards'])


def raw_library(i):
    return Random(key(CONFIG['seed'], 'raw', i)).sample(shapes(4), N)
