"""Only the evaluator may materialize a candidate and obtain its residual."""
from functools import lru_cache
from pathlib import Path

from ..codes.truth import verify
from ..routing.catalogue import apply
from ..routing.native import losses
from ..routing.policy import gate_plan, plan
from ..scaling.policy import require

HERE = Path(__file__).resolve().parent
BUDGET, SIZE = 3, 25


@lru_cache(None)
def lift(g):
    # The diagnostic panel preserves gate identities under g(g(a,b),c).
    return sum(((g >> (2*((g >> (x >> 1)) & 1)+(x & 1))) & 1) << x for x in range(8))


@lru_cache(None)
def menu(k, pair, variant, aligned=False):
    items = plan(k, *pair, 'combined', variant)
    if not aligned:
        return items
    require(k == 7, 'only seven-bit alignment')
    links = tuple(x for x in items if len(x) == 2)
    gates = tuple((f, j, lift(g)) for f, j, g in gate_plan(6, *pair, variant))
    return (links+gates)[:SIZE]


@lru_cache(150000)
def check(k, r, t, recipe):
    f = apply(k, r, t, recipe)
    cost = losses(k, r, t, [f])[0]
    if not cost:
        verify(k, f, r, t)
    return cost, f


@lru_cache(2000)
def label(pair, variant):
    # The training census is restricted to six-bit development statements.
    return tuple(check(6, *pair, item)[0] for item in menu(6, pair, variant))


def evaluate(k, pair, variant, choose, aligned=False):
    """Exactly three distinct queries. Never expose a cost for an untried entry."""
    require(k in (6, 7) and 0 <= variant < 8, 'problem or menu')
    items = menu(k, pair, variant, aligned)
    history = []
    proof = 0
    for _ in range(BUDGET):
        j = choose(tuple(history))
        require(type(j) is int and 0 <= j < SIZE and all(i != j for i, _ in history),
                'duplicate or invalid choice')
        value, table = check(k, *pair, items[j])
        history.append((j, value))
        if value == 0 and not proof:
            proof = table
    return [history, proof]


def hit(parent, record):
    """Tool evaluations replace attempts 510 to 512. First exact hit persists."""
    return bool(0 < parent[2] <= 512-BUDGET or record[1])


def bucket(k, residual):
    """Five nonempty error bands in units of the six-bit residual."""
    if residual <= 0:
        raise ValueError('expected a failure')
    return sum(residual > cut*(1 << (k-6)) for cut in (3, 7, 15, 31))
