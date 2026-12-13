"""Post-study exact capacity of a three-call positional policy on a finite bank."""
from itertools import combinations

from ..routing.native import losses
from ..routing.policy import VARIANTS, bank
from ..scaling.policy import digest, require
from .audit import scalar
from .proposals import HERE, SIZE, bucket, menu
from .run import load, save


def optimum(k, rows):
    """Maximize number solved using only previous error bands, not task IDs."""
    indices = tuple(range(len(rows[0])))
    wins = [0]*len(indices)
    groups = [[0]*5 for j in indices]
    for i, row in enumerate(rows):
        for j, cost in enumerate(row):
            if not cost:
                wins[j] |= 1 << i
            else:
                groups[j][bucket(k, cost)] |= 1 << i

    def constant(triple):
        a, b, c = triple
        return (wins[a] | wins[b] | wins[c]).bit_count()

    def child(first, cases):
        def branch(second):
            choices = [j for j in indices if j != first and j != second]
            score = (cases & wins[second]).bit_count()
            last = []
            for sub in groups[second]:
                remaining = cases & sub
                third = max(choices, key=lambda j: (remaining & wins[j]).bit_count())
                score += (remaining & wins[third]).bit_count()
                last.append(third)
            return score, [second, last]
        return max((branch(j) for j in indices if j != first), key=lambda x: x[0])

    def root(first):
        children = [child(first, group) for group in groups[first]]
        return wins[first].bit_count() + sum(z[0] for z in children), [first, [z[1] for z in children]]

    fixed = max(combinations(indices, 3), key=constant)
    value, tree = max((root(j) for j in indices), key=lambda x: x[0])
    # Independent row-by-row traversal of the certificate.
    def success(row):
        a, branches = tree
        if not row[a]:
            return True
        b, leaves = branches[bucket(k, row[a])]
        if not row[b]:
            return True
        c = leaves[bucket(k, row[b])]
        require(len({a, b, c}) == 3, 'repeated position')
        return row[c] == 0
    require(sum(map(success, rows)) == value, 'bound not attained')
    return dict(fixed=constant(fixed), triple=list(fixed), adaptive=value, tree=tree,
                reachable=sum(0 in row for row in rows), costs=digest(rows))


def census(k, variant, aligned):
    rows = []
    for pair in bank()[k]:
        entries = menu(k, pair, variant, aligned)
        values = [scalar(k, pair, recipe) for recipe in entries]
        require(len(values) == SIZE and [v for v, _ in values] ==
                losses(k, *pair, [table for _, table in values]), 'inconsistent losses')
        rows.append([v for v, _ in values])
    return optimum(k, rows)


if __name__ == '__main__':
    result = {}
    for name, k, aligned in [('main', 6, False), ('wide', 7, False), ('aligned', 7, True)]:
        result[name] = [census(k, v, aligned) for v in range(VARIANTS)]
        print(name, [(r['fixed'], r['adaptive'], r['reachable']) for r in result[name]])
    path = HERE/'results/bound.json'
    if path.exists():
        require(load(path) == result, 'bound drift')
    else:
        save(path, result)
