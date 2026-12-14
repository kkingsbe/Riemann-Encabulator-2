"""One search over operators in any currently admitted coordinate system."""
from collections import Counter, defaultdict, deque
from .core import (Coordinates, Span, action, add, degree, evaluate, monomials,
                   operators, pack, primitive, system, unpack)


def propose(problem, meter):
    """Repeated nonlinear coefficient patterns. No action labels or task metadata."""
    meter.phase = 'propose'
    support = Counter()
    for _, images in operators(problem):
        for p in images:
            meter.pay(len(p)*(1+degree(p)))
            seen = set()
            for k in range(2, degree(p)+1):
                part = {m: c for m, c in p.items() if len(m) == k}
                if not part:
                    continue
                common = Counter(next(iter(part)))
                for m in part:
                    common &= Counter(m)
                meter.pay(k*len(part))
                # Remove the monomial content of a homogeneous component.
                candidate = {tuple(sorted((Counter(m)-common).elements())): c
                             for m, c in part.items()}
                if degree(candidate) and len(candidate) > 1:
                    seen.add(tuple(sorted(primitive(candidate).items())))
            support.update(seen)
    meter.pay(len(support)*len(support).bit_length())
    return [dict(k) for k in sorted(support, key=lambda q: (-support[q], degree(dict(q)), q))
            if support[k] >= 2]


def induce(problem, features, meter):
    """Find exact actions in the proposed coordinates or return unresolved images."""
    meter.phase = 'induce'
    space = Coordinates(features, meter)
    missing, actions = [], []
    for kind, images in operators(problem):
        reduced = []
        for p in features:
            image = action(kind, images, p, meter)
            formula, residual = space.express(image)
            if formula is None:
                missing.append(residual)
            reduced.append(formula)
        actions.append((kind, reduced))
    if missing:
        return None, missing
    return system(len(features), actions), []


def extend(problem, meter, limit=24, recursive=True):
    """Start from each independent seed. Re-enter the same test after every extension."""
    seeds = propose(problem, meter)
    for start in seeds:
        features = [start]
        while len(features) < problem['arity'] and len(features) <= limit:
            reduced, missing = induce(problem, features, meter)
            if reduced:
                return dict(features=list(map(pack, features)), reduced=reduced)
            if not recursive:
                break
            parts = set()
            for residual in missing:
                meter.pay(len(residual)*degree(residual))
                for k in range(1, degree(residual)+1):
                    p = primitive({m: c for m, c in residual.items() if len(m) == k})
                    if p:
                        parts.add(tuple(sorted(p.items())))
            if not parts:
                break
            space = Coordinates(features, meter)
            for q in sorted(parts, key=lambda a: (degree(dict(a)), len(a), a)):
                candidate = dict(q)
                if space.express(candidate)[1]:
                    features.append(candidate)
                    break
            else:
                break
    return None


def obstruction(actions, monomial, meter):
    """A coefficient column vanishes precisely for a common first integral."""
    column = {}
    for j, (kind, images) in enumerate(actions):
        p = action(kind, images, {monomial: 1}, meter)
        if kind == 'map':
            p = add(p, {monomial: 1}, -1)
        column.update({(j,)+m: c for m, c in p.items()})
    return column


def solve(problem, weights, bound, meter, *, optimized=False):
    """No supplied invariant formula. Solve the simultaneous polynomial identities."""
    meter.phase = 'solve'
    actions = operators(problem)
    if optimized:
        # Homogeneous maps preserve total degree. Such blocks cannot cancel each
        # other and constant zero coordinates preserve this separation.
        linear = all(w == 1 for w in weights) and all(not p or {len(m) for m in p} == {1}
                     for _, images in actions for p in images)
        # Put variables with small images first. Branching cost of expansion
        # grows with the number of terms in the chosen coordinates.
        cost = [sum(len(images[i]) for _, images in actions) for i in range(len(weights))]
        meter.pay(sum(cost)+len(weights)*len(weights).bit_length())
        order = sorted(range(len(weights)), key=lambda i: (cost[i], i))
        blocks = list(range(1, bound+1)) if linear else [None]
    else:
        order = list(range(len(weights)))
        blocks = [None]
    for block in blocks:
        span = Span(meter)
        for term in monomials([weights[i] for i in order], block or bound):
            meter.pay(1)
            if block and len(term) != block:
                continue
            m = tuple(sorted(order[i] for i in term))
            kernel = span.append(obstruction(actions, m, meter), {m: 1})
            if kernel:
                return kernel
    return None


def lift(view, result, meter):
    meter.phase = 'lift'
    return evaluate(result, list(map(unpack, view['features'])), meter)


def peel(problem, bound, meter):
    """Direct sparse control. Discard every coefficient forced to zero by a singleton row."""
    meter.phase = 'peel'
    actions = operators(problem)
    columns = {}
    incidence = defaultdict(set)
    for m in monomials([1]*problem['arity'], bound):
        data = obstruction(actions, m, meter)
        if not data:
            return {m: 1}
        columns[m] = data
        meter.pay(len(data))
        for equation in data:
            incidence[equation].add(m)
    queue = deque(row for row in incidence if len(incidence[row]) == 1)
    while queue:
        terms = incidence[queue.popleft()]
        if terms:
            m = next(iter(terms))
            for row in columns.pop(m):
                meter.pay(1)
                incidence[row].remove(m)
                if len(incidence[row]) == 1:
                    queue.append(row)
    span = Span(meter)
    for m in sorted(columns, key=lambda key: len(columns[key])):
        kernel = span.append(columns[m], {m: 1})
        if kernel:
            return kernel
    return None


def flattened(problem, links, weights, bound, meter):
    """The same candidate space, expanded in raw variables before solving."""
    meter.phase = 'flat'
    span = Span(meter)
    actions = operators(problem)
    decoders = [list(map(unpack, row['features'])) for row in reversed(links)]
    for m in monomials(weights, bound):
        value = {m: 1}
        for features in decoders:
            value = evaluate(value, features, meter)
        column = {}
        for j, (kind, images) in enumerate(actions):
            p = action(kind, images, value, meter)
            if kind == 'map':
                p = add(p, value, -1)
            column.update({(j,)+u: v for u, v in p.items()})
        recipe = span.append(column, {m: 1})
        if recipe:
            for features in decoders:
                recipe = evaluate(recipe, features, meter)
            if degree(recipe):
                return primitive(recipe)
    return None
