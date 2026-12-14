"""Independent checks. No imports from the search, compiler or learner."""
from functools import lru_cache
from itertools import combinations, product, accumulate
from ..library import digest, require
from ..envelopes.engine import restart, unpack


def source_proof(source, publication):
    """Check every possible cheaper word against the compressed implications."""
    original = restart(source)
    book = publication['frozen']
    require(book['source'] == digest(original) and len(book['bank']) == 6, 'wrong source')
    rows = unpack(original)
    words = clauses = uncovered = 0
    for k, (layer, examples) in enumerate(zip(book['bank'], publication['proofs'], strict=True), 3):
        positions = list(combinations(range(k+1), 3))

        def support(points):
            return sum(1 << u for u, (i, j, h) in enumerate(positions)
                       if points[i]+points[h] == 2*points[j])

        require(len(layer) == 36, 'missing pair')
        for ix, (cell, witnesses) in enumerate(zip(layer, examples, strict=True)):
            a, b = ix//6+1, ix%6+1
            prices = cell['prices']
            cap = rows[k][ix][0]
            require(cell['cap'] == cap and sorted(prices) == prices and
                    len(witnesses) == len(prices), 'bad bounds')
            planes = [0]*(len(positions)+k-1)
            for i, w in enumerate(witnesses):
                require(len(w) == k+1 and w[:3] == [0, a, a+b] and
                        w[-1] == prices[i] < cap and all(type(y) is int and 1 <= y-x <= 6
                        for x, y in zip(w, w[1:])), 'not a cheaper example')
                signature = support(w)
                for u, (_, center, _) in enumerate(positions):
                    if signature >> u & 1:
                        planes[u] |= 1 << i
                        planes[len(positions)+center-1] |= 1 << i
                clauses += 1
                uncovered += int(signature == 0)
            require(planes == cell['planes'], 'wrong clauses or cached union')
            # A retained obstruction of equal or lower price with a subset
            # of the word's equalities is enough to cover that word.
            prefixes = [0]*(6*k+1)
            for v in range(6*k+1):
                prefixes[v] = (1 << sum(p <= v for p in prices))-1
            for tail in product(range(1, 7), repeat=k-2):
                total = a+b+sum(tail)
                if total >= cap:
                    continue
                pts = tuple(accumulate((0, a, b, *tail)))
                possible = prefixes[total]
                for u, (i, j, h) in enumerate(positions):
                    if pts[i]+pts[h] != pts[j]*2:
                        possible &= ~planes[u]
                require(possible != 0, 'uncovered counterexample')
                words += 1
    require(words == publication['stats']['counterexamples'] and
            clauses == publication['stats']['clauses'], 'incorrect source counts')
    return dict(cheaper=words, clauses=clauses, empty_clauses=uncovered)


def side_conditions(q, evidence):
    """Derive each forbidden triple directly from the target's defining equations."""
    n = q['length']
    expected, missing = [], 0
    for window in range(2, 9):
        for left in range(n-window+1):
            mask = 0
            for index, (x, y, z) in enumerate(combinations(range(left, left+window+1), 3)):
                if q['family'] == 'route':
                    # Equal arc counts make this a pair of consecutive equal-size blocks.
                    valid = x+z == 2*y
                else:
                    # The unique path between these spine vertices contains the observer.
                    valid = y in set(q['landmarks'])
                if valid:
                    mask |= 1 << index
                else:
                    missing += 1
            expected.append([left, window, mask])
    require(evidence == expected and missing > 0, 'unproved hypothesis')
    return missing


def witness(q, result):
    """Evaluate the claimed object in its own problem, with no path bounds."""
    n = q['length']
    cost, seq = result
    require(type(cost) is int, 'bad cost')
    if cost == 127:
        require(seq is None, 'unexpected finite witness')
        return
    require(type(seq) is list and all(type(z) is int for z in seq), 'bad witness')
    if q['family'] == 'route':
        weights = {(i, j):d for i, j, d in q['arcs']}
        require(seq[0] == 0 and sorted(seq) == list(range(n+1)), 'not Hamiltonian')
        tolls = [weights[i, j] for i, j in zip(seq, seq[1:])]
        require(sum(tolls) == cost, 'invalid toll')
        for d in range(1, n//2+1):
            for start in range(n+1-2*d):
                require(sum(tolls[start:start+d]) != sum(tolls[start+d:start+2*d]), 'square')
    else:
        require(len(seq) == n+len(q['leaves']) and sum(seq) == cost and
                all(1 <= d <= 6 for d in seq), 'invalid lengths')
        edges = [(j, j+1) for j in range(n)]+[(u, n+1+i) for i, u in enumerate(q['leaves'])]
        graph = [[] for _ in range(len(edges)+1)]
        for (i, j), d in zip(edges, seq):
            graph[i].append((j, d))
            graph[j].append((i, d))
        for tag in q['landmarks']:
            stack = [(tag, -1, 0)]
            seen = set()
            while stack:
                node, parent, dist = stack.pop()
                require(dist not in seen, 'landmark collision')
                seen.add(dist)
                stack.extend((v, node, dist+d) for v, d in graph[node] if v != parent)


def prove(q, result):
    """Refute every strictly cheaper solution by a separate decision procedure."""
    witness(q, result)
    cap, _ = result
    n = q['length']
    visits = 0
    if q['family'] == 'route':
        arcs = [[] for _ in range(n+1)]
        for i, j, d in q['arcs']:
            arcs[i].append((j, d))

        def walk(v, unvisited, labels, total):
            nonlocal visits
            visits += 1
            left = unvisited.bit_count()
            require(left, 'cheaper Hamiltonian route')
            for nxt, toll in arcs[v]:
                # Every disjoint pair of consecutive tolls costs at least three.
                if not ((unvisited >> nxt) & 1) or total+toll+left-1+(left-1)//2 >= cap:
                    continue
                trial = labels+(toll,)
                for d in range(1, len(trial)//2+1):
                    if sum(trial[-d:]) == sum(trial[-2*d:-d]):
                        break
                else:
                    walk(nxt, unvisited ^ (1 << nxt), trial, total+toll)
        walk(0, (2 << n)-2, (), 0)
    else:
        # Build the tree vertex by vertex. The distance to each new vertex
        # must be new in every active observer's row of the distance matrix.
        parent = list(range(n))+q['leaves']
        observers = set(q['landmarks'])
        size = len(parent)
        def grow(coords, observations, total):
            nonlocal visits
            visits += 1
            t = len(coords)-1
            require(t < size, 'cheaper tree')
            for d in range(1, min(6, cap-total-(size-t))+1):
                new = {}
                for u, distances in observations.items():
                    length = distances[parent[t]]+d
                    if length in distances:
                        break
                    new[u] = distances+(length,)
                else:
                    x = coords[parent[t]]+d
                    if t+1 in observers:
                        new[t+1] = tuple(x-y for y in coords)+(0,)
                    grow(coords+(x,), new, total+d)
        grow((0,), {}, 0)
    return visits
