"""One bounded generation. Only admitted methods enter the next proposal pool."""
from .library import digest, encode, require


def permutation(n, count, seed):
    """Sparse Fisher-Yates. The proposal budget does not require enumerating the space."""
    swap = {}
    for i in range(min(count, n)):
        j = i + int(digest([seed, i]), 16) % (n-i)
        yield swap.get(j, j)
        swap[j] = swap.get(i, i)


def proposals(lib, seed, limit, nodes, arm):
    keys = list(lib.atoms.values()) if arm == 'flat' else list(lib.records)
    n = len(keys)
    tests = lib.spec['tests']
    for index in permutation(len(tests)*n*(n-1), limit, seed):
        pair, j = divmod(index, n-1)
        t, i = divmod(pair, n)
        a, b = keys[i], keys[j + (j >= i)]
        if 1 + lib.sizes[a] + lib.sizes[b] > nodes:
            continue
        body = lib.binary(tests[t], a, b)
        key = digest(body)
        if key not in lib.records:
            yield key, body


def score(rows, routes):
    costs = [r['costs'][leaf] + (r['inspect']+depth if depth else 0)
             for r, (leaf, depth) in zip(rows, routes, strict=True)]
    return dict(work=sum(costs), solves=sum(r['positive'] and c <= r['cap']
                                           for r, c in zip(rows, costs)))


def rank(rec):
    return rec['work'], -rec['solves']


def evaluate(lib, key, rows):
    return score(rows, [lib.route(key, r['features']) for r in rows])


def generation(lib, rows, config, index, seed):
    """Memoize per-case routes for all saved methods. Do not mutate the live library."""
    require(rows and len(rows) <= config['examples'], 'observation budget')
    for row in rows:
        require(set(row['costs']) == set(lib.atoms) and
                all(type(c) is int and c > 0 for c in row['costs'].values()) and
                set(row['features']) == set(lib.spec['tests']) and
                all(type(v) is bool for v in row['features'].values()) and
                type(row['positive']) is bool and type(row['cap']) is int and row['cap'] > 0
                and type(row['inspect']) is int and row['inspect'] >= 0, 'unverified observation')
    routes, scores, known = {}, {}, set()
    proof_cost = sum(sum(r['costs'].values()) for r in rows)
    overhead = sum(r['inspect'] for r in rows)
    candidates, log = {}, []

    def assess(body):
        nonlocal overhead
        parents = body['parents']
        rule = body['rule']
        if parents:
            a, b = (routes[p] for p in parents)
            path = [(leaf, d+1) for r, u, v in zip(rows, a, b)
                    for leaf, d in [u if r['features'][rule] else v]]
        else:
            path = [(rule, 0)]*len(rows)
        overhead += 1 + len(rows)*(1+bool(parents))
        effect = tuple(k for k, _ in path)
        return path, effect, score(rows, path)

    for k, body in lib.records.items():
        routes[k], effect, scores[k] = assess(body)
        known.add(effect)
    incumbent = min(scores, key=lambda k: (*rank(scores[k]), k))
    atom = min(lib.atoms.values(), key=lambda k: (*rank(scores[k]), k))
    arm = config['arm']
    for key, body in proposals(lib, seed, config['proposals'], config['nodes'], arm):
        _, effect, result = assess(body)
        # Strict savings over both parents, and no lost budgeted solves.
        useful = effect not in known and all(
            result['work'] < scores[p]['work'] and result['solves'] >= scores[p]['solves']
            for p in body['parents'])
        log.append([key, result, useful])
        if useful:
            merit = (*rank(result), key)
            if effect not in candidates or merit < candidates[effect][0]:
                candidates[effect] = (merit, key, body, result)
    choices = sorted(candidates.values(),
                     key=lambda c: digest([seed, 'random', c[1]]) if arm == 'random' else c[0])
    selected = []
    for _, key, body, result in choices[:config['keep']]:
        overhead += len(encode(body)) + 1 + sum(lib.sizes[p] for p in body['parents'])
        selected.append(dict(key=key, body=body, score=result,
                             parents=[scores[p] for p in body['parents']]))
    best = min([(rank(v), k, v) for k, v in scores.items()] +
               [(rank(s['score']), s['key'], s['score']) for s in selected], key=lambda t: t[:2])
    return dict(generation=index, seed=seed, observations=digest(rows), count=len(rows),
                evaluated=len(log), proposals=digest(log), qualifying=len(choices),
                incumbent=dict(key=incumbent, **scores[incumbent]), primitive=scores[atom],
                best=dict(key=best[1], **best[2]), admitted=selected,
                cost=dict(execution=proof_cost, search=overhead, total=proof_cost+overhead))
