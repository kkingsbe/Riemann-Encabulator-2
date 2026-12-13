"""Reproduce a held-out decision and its first counterexample from run zero."""
from ..codes.truth import verify
from ..discovery.independent import cases
from ..routing.catalogue import apply, lemmas
from ..scaling.policy import require
from .audit import trace
from .proposals import HERE, menu
from .run import stream


def example():
    fit, test = (next(stream(HERE/'results', phase)) for phase in ('fit', 'test'))
    pair = (10, 2)
    _, _, expert, methods = next(x for x in test['panels']['6'] if tuple(x[:2]) == pair)
    require(all(x[0] for x in expert), 'expert already solved')
    for arm, data in [('adaptive', methods[0]), ('masked', methods[2])]:
        spec = fit['methods'][arm]['spec']
        trace(6, pair, arm, spec, data)
        print(arm, data)
    plans = menu(6, pair, fit['methods']['adaptive']['spec'][0])
    attempted, table = methods[0]
    a = plans[attempted[0][0]]
    rejected = apply(6, *pair, a)
    wrong = []
    for x, (left, middle, right, image) in enumerate(cases(6, pair[0])):
        triple = 4*(rejected >> left & 1)+2*(rejected >> middle & 1)+(rejected >> right & 1)
        encoded = rejected >> image & 1
        target = pair[1] >> triple & 1
        if encoded != target:
            wrong.append((format(x, '08b'), encoded, target))
    require(wrong[0] == ('00100000', 1, 0) and len(wrong) == attempted[0][1] == 68,
            'different failure')
    b = plans[attempted[1][0]]
    require(attempted[1][1] == 0 and verify(6, table, *pair), 'unverified rescue')
    print('Failure', a, 'first counterexample', wrong[0])
    print('Rescue', lemmas()[b[0]], lemmas()[b[1]], 'table', table)


if __name__ == '__main__':
    example()
