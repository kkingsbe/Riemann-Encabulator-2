"""Derive a finite instruction set, then search for a cheap certified program."""
from collections import Counter
from functools import lru_cache

from ..conjectures.domain import OUT as PRIOR, read
from ..conjectures.proof import certify
from ..scaling.policy import digest, require
from .engine import CHILDREN, CHARGE, PARTS, Trial, essential, support, terminal_cost

# A | BC | D, then the same prefix-first order on AB | CD and at both scales.
FIXED = {'direct': [], 'fixed': ['ABCE', 'BCDE', 'BCDT'],
         'prior_empirical': ['BCDE', 'ABCE', 'BCDT'],
         'balanced': ['ABE', 'CDE', 'CDT'],
         'nested': ['ABE', 'BCE', 'CDE', 'CDT', 'ABCE', 'BCDE', 'BCDT']}


def prior():
    model = read(PRIOR/'fit.json')
    require(digest(model) == read(PRIOR/'seed.json')['fit'], '8H-B binding')
    return model


def registry(model):
    require(certify(model['laws']) == model['proofs'], 'invalid certificate')
    return {'8H-B': digest([model['laws'], model['proofs']])}


def derive(model):
    """Project obligations along every one-leaf truncation, starting at the goal."""
    proof = registry(model)
    trace = []
    need = {'ABCD': {'low', 'high', 'coverage'}}
    for length in (4, 3):
        for parent in sorted(s for s in need if len(s) == length):
            for role, child in [('prefix', parent[:-1]), ('suffix', parent[1:])]:
                rules = model['proofs'][role]['rules']
                inherited = sorted(need[parent].intersection(rules))
                trace.append(dict(parent=parent, role=role, child=child,
                                  steps={k: rules[k] for k in inherited}))
                need.setdefault(child, set()).update(inherited)
    tokens = {}
    for s in PARTS:
        require({'low', 'high'} <= need[s], 'missing endpoint derivation')
        tokens[s+'E'] = []
        role = 'prefix'
        if 'coverage' in need[s]:
            tokens[s+'T'] = []
            role = 'suffix'
        tokens[s+'W'] = model['laws'][role]['proven']
    return dict(requires=proof, derivation=trace, tokens=tokens)


def empirical(model):
    # The same intervals and test types. No proof filtering of triple tests.
    return {s+c: model['laws']['suffix' if s.endswith('D') else 'prefix']['empirical']
            if c == 'W' else [] for s in PARTS for c in CHARGE}


def plan(order, tokens):
    return dict(order=list(order), masks={t: tokens[t] for t in order if t.endswith('W')})


def load(operation, available, model, fallback):
    """A missing proof disables the dependent operation. A corrupt one aborts."""
    if '8H-B' not in available:
        require(fallback in FIXED, 'unavailable fallback')
        return fallback, plan(FIXED[fallback], {})
    proof = derive(model)
    require(proof == operation['proof'] and proof['requires'] == available, 'derivation')
    order = operation['plan']['order']
    require(len(set(order)) == len(order) <= 4 and set(order) <= set(proof['tokens']),
            'invalid bytecode')
    require(plan(order, proof['tokens']) == operation['plan'], 'modified masks')
    return 'compiled', operation['plan']


def training(paths):
    rows, cost = [], 0
    for path in paths:
        trial = Trial(path)
        flags = {}
        for part in PARTS:
            h = trial.build(part).table
            flags[part] = [len(h), essential(h), support(h, 3) == 255, support(h, 4)]
            cost += sum(CHARGE.values())*len(h)
        code, result = trial.finish()
        cost += trial.work
        rows.append([list(path), code, result.fingerprint if result else None, flags])
    return dict(rows=rows, work=cost)


def search(data, tokens, orders=None):
    """Exact prefix search. Development widths are constant within each interval."""
    rows = data['rows']
    sizes = {s: rows[0][-1][s][0] for s in PARTS}
    require(all(row[-1][s][0] == sizes[s] for row in rows for s in PARTS), 'mixed shapes')
    n = len(rows)
    good = sum(1 << i for i, row in enumerate(rows) if row[1] == 0)
    slow = sum(1 << i for i, row in enumerate(rows) if row[1] != 1)
    k = (sizes['AB']*sizes['CD']//2).bit_length()-1
    calls, passing = Counter(), {}
    for token, masks in tokens.items():
        part, c = token[:-1], token[-1]
        def ok(flags):
            if c == 'W':
                return all(flags[3] & mask for mask in masks)
            return flags[1 if c == 'E' else 2]
        passing[token] = sum(1 << i for i, row in enumerate(rows) if ok(row[-1][part]))
        calls['feature_rows'] += n*(len(masks) or 1)

    @lru_cache(None)
    def build(part, built):
        if len(part) == 1 or part in built:
            return 0, built
        cost = sizes.get(part, 0)
        for child in CHILDREN[part]:
            extra, built = build(child, built)
            cost += extra
        return cost, built | {part}

    def visit(order, live, cost, built):
        calls['programs'] += 1
        m = live.bit_count()
        terminal = terminal_cost(k, 1)*m + (8 << k)*(live & slow).bit_count()
        score = ((good & ~live).bit_count(), cost + m*build('ABCD', built)[0] + terminal,
                 len(order), order)
        if orders is None or order in orders:
            yield score
        if (orders is None and len(order) == 4) or (orders is not None and order not in prefixes):
            return
        for token in sorted(tokens):
            nxt = order + (token,)
            if orders is not None:
                if nxt not in prefixes and nxt not in orders:
                    continue
            elif token in order or (token[-1] in 'TW' and
                    token[:-1]+('T' if token[-1] == 'W' else 'W') in order):
                continue
            s, c = token[:-1], token[-1]
            extra, built2 = build(s, built)
            bill = extra + sizes[s]*CHARGE[c] + len(tokens[token])
            yield from visit(nxt, live & passing[token], cost + m*bill, built2)

    if orders is not None:
        prefixes = {order[:j] for order in orders for j in range(len(order))}
    scores = list(visit((), (1 << n)-1, 0, frozenset()))
    best = min(scores)
    return dict(positives=good.bit_count(), evaluated=len(scores), missed=best[0], work=best[1],
                plan=plan(best[-1], tokens), scoring=dict(calls), ledger=digest(scores),
                development_cost=data['work'] + sum(calls.values()))


def fixed_choice(data):
    orders = {tuple(order): name for name, order in FIXED.items()}
    choice = search(data, {t: [] for order in orders for t in order}, orders)
    return orders[tuple(choice['plan']['order'])]
