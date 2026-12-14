"""Trusted mathematical adapters. Question identities exclude sampling metadata."""
from functools import lru_cache
from random import Random

from ..library import require, digest

GRAPH = 'list-coloring'
FIELD = 'product-avoidance'
# size, lower edge probability in thousandths, width of probability interval
LEVELS = {GRAPH: [(20, 750, 25), (24, 540, 25), (29, 425, 25)],
          FIELD: [(23, 900, 25), (27, 675, 25), (31, 552, 25)]}
TRAIN = (24, 690, 90)


def draw(seed, domain, spec, training=False):
    require(domain in LEVELS and (not training or domain == GRAPH), 'source only')
    n, low, delta = spec
    field = domain == FIELD
    q = 7 if field else (6 if training else 5)
    rng = Random(seed)
    planted = not training and rng.random() < .25
    p = (low + delta*rng.random())/1000
    if planted and not field:
        p = min(1, p*1.25)
    lists = [sorted(rng.sample(range(int(field), q), rng.randint(3, 5))) for _ in range(n)]
    example = [rng.choice(site) for site in lists]
    laws = []
    for i in range(n):
        for j in range(i):
            if rng.random() >= p:
                continue
            if field:
                b = example[i]*example[j] % q
                laws.append([i, j, rng.choice([c for c in range(1, q) if not planted or b != c])])
            elif not planted or example[i] != example[j]:
                laws.append([i, j])
    definition = dict(domain=domain, alphabet=q, laws=laws)
    return dict(definition=definition, hypotheses=lists), planted


def validate(question):
    require(set(question) == {'definition', 'hypotheses'}, 'bad question')
    d, lists = question['definition'], question['hypotheses']
    require(set(d) == {'domain', 'alphabet', 'laws'} and d['domain'] in LEVELS, 'bad definition')
    q, n, field = d['alphabet'], len(lists), d['domain'] == FIELD
    require(type(q) is int and (q == 7 if field else 2 <= q <= 8) and 2 <= n <= 31, 'limits')
    for site in lists:
        require(site and all(type(x) is int and int(field) <= x < q for x in site)
                and site == sorted(set(site)), 'bad list')
    seen = set()
    for law in d['laws']:
        require(len(law) == 2+field and all(type(x) is int for x in law), 'bad law')
        i, j = law[:2]
        require(0 <= j < i < n and (i,j) not in seen and
                (not field or 1 <= law[2] < q), 'bad incidence')
        seen.add((i,j))
    return q, n, field


@lru_cache(maxsize=32)
def table(q, coefficient):
    if not coefficient:
        return tuple(1 << x for x in range(q))
    # xy = c has the unique forbidden y = c / x on the multiplicative group.
    return (0,) + tuple(1 << (coefficient*pow(x, -1, q) % q) for x in range(1,q))


def translate(question):
    q, n, field = validate(question)
    laws = question['definition']['laws']
    flat = [n, q, len(laws), *(sum(1 << x for x in site) for site in question['hypotheses'])]
    for law in laws:
        flat.extend(law[:2])
        flat.extend(table(q, law[2] if field else 0))
    return flat


def original(question):
    q, n, field = validate(question)
    laws = question['definition']['laws']
    return [int(field), n, q, len(laws),
            *(x for site in question['hypotheses'] for x in [len(site), *site]),
            *(x for law in laws for x in law)]


def sample(key, domain, spec, size, used, training=False):
    batch = []
    for j in range(size):
        root = digest([key, domain, list(spec), j])
        question, planted = draw(root, domain, spec, training)
        signature = digest(question)
        require(signature not in used, 'repeated problem')
        used.add(signature)
        batch.append(dict(id=signature, seed=root, planted=planted, question=question))
    return batch
