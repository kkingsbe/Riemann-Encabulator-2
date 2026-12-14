"""Online conditional minimum programs and matched direct search.

Internal terms are (endpoint, remaining set, last toll, cumulative tolls,
path, required arcs). A bucket is the term's certified lower bound. There
is no executable payload, and no access here to future exclusions.
"""
from collections import Counter
from bisect import insort
from hashlib import sha256
import marshal

from .problem import INF
from ..implications.policy import compile_moves
from ..envelopes.core import Meter
from ..library import require

OCTET = tuple(bytes([i]) for i in range(128))


def prepare(graph, horizon, ledger):
    meter = Meter()
    moves = None
    if horizon:
        name = {2: 'adjacent', 4: 'local4', 6: 'local6', 8: 'direct8'}[horizon]
        moves, _ = compile_moves(graph, None, name, meter)
    n = graph['length']
    adj = [[] for _ in range(n+1)]
    for j, (i, v, d) in enumerate(graph['arcs']):
        if v:
            adj[i].append((d, v, 1 << v, 1 << j))
    for row in adj:
        row.sort()
    ledger['setup'] += 5*len(graph['arcs'])+meter.total
    return adj, moves


def suffixes(adj, n, ledger, depth):
    """Learn the least cost of an all-open suffix avoiding equal adjacent tolls.

    At most two different first tolls can be needed for any previous toll.
    Depth zero abstains. A negative depth ignores adjacent toll equality.
    """
    rows = {}
    tested = combined = 0

    def derive(u, left):
        nonlocal tested, combined
        key = left*(n+1)+u
        if key in rows:
            return rows[key]
        low, alt, first = INF, INF, 0
        tested += len(adj[u])
        for d, v, mark, _ in adj[u]:
            if not left & mark:
                continue
            combined += 1
            after = left ^ mark
            if after:
                prev, a, b = derive(v, after)
                price = d+(b if prev == d and depth > 0 else a)
            else:
                price = d
            if price < low:
                if first != d:
                    alt = low
                first, low = d, price
            elif d != first and price < alt:
                alt = price
        rows[key] = first, low, alt
        return rows[key]

    if depth:
        root = (2 << n)-2
        if abs(depth) >= n:
            derive(0, root)
        else:
            for left in range(2, root, 2):
                if left.bit_count() == abs(depth):
                    for v in range(1, n+1):
                        if left >> v & 1 == 0:
                            derive(v, left)
            ledger['subset'] += root//2*(n+1)
    ledger['proposal'] += tested+combined*6+len(rows)*3
    return rows


def state(n):
    buckets = [[] for _ in range(6*n+1)]
    buckets[0].append((0, (2 << n)-2, 0, OCTET[0], OCTET[0], 0))
    return buckets, [{} for _ in buckets], []


class Solver:
    def __init__(self, graph, style, horizon=0, depth=None, slack=None):
        require(style in ('scan', 'guard', 'direct', 'restart', 'global'), 'unknown method')
        self.n, self.style = graph['length'], style
        self.depth = self.n if depth is None else depth
        self.bill = Counter()
        self.adj, self.moves = prepare(graph, horizon, self.bill)
        self.incoming = [0]*(self.n+1)
        self.outgoing = [0]*(self.n+1)
        for j, (u, v, _) in enumerate(graph['arcs']):
            if v:
                self.incoming[v] |= 1 << j
                self.outgoing[u] |= 1 << j
        self.bill['setup'] += len(graph['arcs'])*2
        self.dp = suffixes(self.adj, self.n, self.bill, self.depth)
        self.live, self.parked, self.found = state(self.n)
        self.ceiling = self.n*6
        if slack is not None:
            bound = self.dp[((2 << self.n)-2)*(self.n+1)][1]
            self.ceiling = min(self.ceiling, bound+slack)
            self.bill['select'] += 3
        self.count = Counter()
        self.checkpoints = []

    def checkpoint(self):
        # Serialize only internally produced primitive data. This API never
        # decodes an external checkpoint. Version 2 does not encode aliases.
        if self.style == 'restart':
            self.live, self.parked, _ = state(self.n)
        fields = (self.dp, self.moves, self.live, self.parked, self.found, self.ceiling)
        raw = marshal.dumps(fields, 2)
        code = sha256(raw).hexdigest()
        self.dp, self.moves, self.live, self.parked, self.found, self.ceiling = marshal.loads(raw)
        self.checkpoints.append([code, len(raw)])
        words = (len(raw)+7)//8
        self.bill['serialize'] += words
        self.bill['digest'] += words
        self.bill['load'] += words

    def answer(self, closed):
        self.bill['degrees'] += 2*self.n+1
        if (any(not (bits & ~closed) for bits in self.incoming[1:]) or
                not self.outgoing[0] & ~closed or
                sum(not (bits & ~closed) for bits in self.outgoing[1:]) > 1):
            self.count['degree_failure'] += 1
            return INF, None
        if self.style == 'direct':
            return self.depth_first(closed)
        if self.style == 'restart':
            self.live, self.parked, _ = state(self.n)
        result = self.refine(closed)
        if result[0] > self.ceiling and self.ceiling < self.n*6:
            self.count['fallback'] += 1
            return self.depth_first(closed)
        return result

    def admit(self, price, path, bits):
        require(type(path) is bytes, 'invalid route encoding')
        entry = price, path, bits
        if not self.found or self.found[-1][0] <= price:
            self.found.append(entry)
            self.bill['publish'] += 2
        else:
            insort(self.found, entry, key=lambda item: item[0])
            self.bill['publish'] += 2+len(self.found).bit_length()+len(self.found)//2

    def incumbent(self, closed):
        for i, (cost, path, bits) in enumerate(self.found, 1):
            if not bits & closed:
                self.bill['incumbent'] += i
                return cost, path
        self.bill['incumbent'] += 1+len(self.found)
        return INF, None

    def depth_first(self, closed):
        n, moves, rows, depth = self.n, self.moves, self.dp, self.depth
        best, winner = self.incumbent(closed)
        winner_mask = expanded = scanned = tests = look = admitted = 0
        seq, path = [0], [0]
        graph = [[e for e in row if not e[3] & closed] for row in self.adj]
        self.bill['restrict'] += 2*sum(map(len, self.adj))

        def dfs(u, left, last, used):
            nonlocal best, winner, winner_mask, expanded, scanned, tests, look, admitted
            k = len(seq)
            toll = seq[-1]
            expanded += 1
            window = moves[k-1][last] if moves else None
            for d, v, mark, arc in graph[u]:
                scanned += 1
                y = toll+d
                if y+n-k >= best:
                    break
                if not left & mark or (window and toll+window[d-1] >= best):
                    continue
                after = left ^ mark
                if after and abs(depth) >= n-k:
                    look += 1
                    label, a, b = rows[after*(n+1)+v]
                    if y+(b if label == d and depth > 0 else a) >= best:
                        continue
                for j in range(1, k//2+1):
                    tests += 1
                    if y+seq[k-2*j] == 2*seq[k-j]:
                        break
                else:
                    admitted += 1
                    if not after:
                        best, winner, winner_mask = y, bytes(path)+OCTET[v], used | arc
                        break
                    path.append(v)
                    seq.append(y)
                    dfs(v, after, d, used | arc)
                    path.pop()
                    seq.pop()

        dfs(0, (2 << n)-2, 0, 0)
        if winner_mask:
            self.admit(best, winner, winner_mask)
        self.charge(expanded, scanned, tests, look, admitted)
        return best, winner

    def charge(self, expanded, scanned, tests, look, admitted):
        self.bill['expand'] += 4*expanded
        self.bill['edge'] += 4*scanned
        self.bill['test'] += 3*tests
        self.bill['select'] += 4*look
        self.bill['retain'] += 6*admitted
        self.count.update(expanded=expanded, scanned=scanned, tested=tests, admitted=admitted,
                          discarded=scanned-admitted)

    def refine(self, closed):
        style, n, moves, rows, depth = self.style, self.n, self.moves, self.dp, self.depth
        use, pending, specials = style == 'guard', self.live, self.parked
        expanded = scanned = tests = look = admitted = held = watch = skipped = 0
        best, winner = self.incumbent(closed)
        done = False
        for price, pool in enumerate(pending):
            if price >= best or price > self.ceiling:
                break
            if use:
                sleeping = specials[price]
                watch += len(sleeping)
                for edge in tuple(sleeping):
                    if not edge & closed:
                        awake = sleeping.pop(edge)
                        pool.extend(awake)
                        watch += len(awake)
            deferred = []
            while pool:
                term = pool.pop()
                u, left, last, seq, path, needs = term
                hit = needs & closed
                if hit and (use or style == 'scan'):
                    if use:
                        sleeping.setdefault(hit & -hit, []).append(term)
                    else:
                        deferred.append(term)
                    held += 1
                    continue
                if not left:
                    self.admit(price, path, needs)
                    if hit:
                        continue
                    best, winner, done = price, path, True
                    break
                expanded += 1
                k = len(seq)
                toll = seq[-1]
                window = moves[k-1][last] if moves else None
                for d, v, mark, arc in self.adj[u]:
                    scanned += 1
                    if not left & mark or (style == 'restart' and closed & arc):
                        continue
                    y = toll+d
                    after = left ^ mark
                    lower = y+n-k
                    if after and abs(depth) >= n-k:
                        look += 1
                        label, a, b = rows[after*(n+1)+v]
                        lower = y+(b if label == d and depth > 0 else a)
                    if window:
                        lower = max(lower, toll+window[d-1])
                    if lower > self.ceiling or (style == 'restart' and lower >= best):
                        skipped += 1
                        continue
                    for j in range(1, k//2+1):
                        tests += 1
                        if y+seq[k-2*j] == 2*seq[k-j]:
                            break
                    else:
                        # Every descendant inherits the parent's proved bound.
                        value = max(price, lower)
                        if not after:
                            require(value == y, 'terminal bound')
                        pending[value].append((v, after, d, seq+OCTET[y], path+OCTET[v], needs | arc))
                        admitted += 1
            if deferred:
                pool.extend(reversed(deferred))
            if done:
                break
        self.charge(expanded, scanned, tests, look, admitted)
        self.bill['conditional'] += 2*watch+held*(5 if use else 3)+expanded+price+1
        self.count.update(deferred=held, rejected_by_bound=skipped, watch=watch)
        return best, winner
