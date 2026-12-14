"""A separate decision search. No imports from the optimizer or learning code."""
from ..library import require


class Judge:
    def __init__(self, graph):
        n = self.n = graph['length']
        self.weight = {}
        self.incoming = [[] for _ in range(n+1)]
        self.rows = [[] for _ in range(n+1)]
        for bit, (u, v, w) in enumerate(graph['arcs']):
            require(0 <= u <= n and 0 <= v <= n and u != v and 1 <= w <= 6
                    and (u, v) not in self.weight, 'invalid arc')
            self.weight[u, v] = (w, 1 << bit)
            if v:
                self.rows[u].append((v, w, 1 << bit))
                self.incoming[v].append((u, w))
        # Independent bottom-up construction. Store two (price, first toll)
        # pairs per (vertex, remaining vertices). A preceding step rules
        # out at most one class. This is only a relaxation for longer blocks.
        self.bounds = {}
        work = 5*len(self.weight)
        full = (1 << n)-1
        for mask in range(1, full+1):
            groups = {}
            rest = mask
            while rest:
                bit = rest & -rest
                rest -= bit
                v = bit.bit_length()
                after = mask ^ bit
                base = self.bounds.get((v, after))
                work += 3+len(self.incoming[v])
                for u, weight in self.incoming[v]:
                    if (u and mask >> (u-1) & 1) or (not u and mask != full):
                        continue
                    work += 5
                    if after:
                        smaller, other = base
                        d = (smaller if smaller[1] != weight else other)[0]+weight
                    else:
                        d = weight
                    if d < 127:
                        candidates = groups.setdefault(u, {})
                        candidates[weight] = min(candidates.get(weight, 127), d)
            for u in ([0] if mask == full else range(1, n+1)):
                if u and mask >> (u-1) & 1:
                    continue
                candidates = groups.get(u, {})
                options = sorted((v, w) for w, v in candidates.items())
                work += 2+len(options)*2
                self.bounds[u, mask] = (options+[(127, 0)]*2)[:2]
        self.setup_work = work
        self.work = 0
        self.nodes = 0

    def check(self, closed, answer):
        optimum, path = answer
        n = self.n
        require(type(optimum) is int and (optimum == 127 or n <= optimum <= 6*n), 'bad price')
        work = 1
        if optimum == 127:
            require(path is None, 'false infeasibility format')
        else:
            require(path[0] == 0 and sorted(path) == list(range(n+1)), 'not Hamiltonian')
            labels = []
            for u, v in zip(path, path[1:]):
                w, bit = self.weight[u, v]
                require(not (closed & bit), 'closed arc')
                labels.append(w)
            require(sum(labels) == optimum, 'bad cost')
            work += 4*n
            for d in range(1, n//2+1):
                for i in range(n+1-2*d):
                    require(sum(labels[i:i+d]) != sum(labels[i+d:i+2*d]), 'equal consecutive blocks')
                    work += 2*d+1
        # No learned index, agenda, saved answer, horizon or optimizer
        # receipts are used to refute a cheaper route.
        rows = [[(v, w, 1 << (v-1)) for v, w, bit in row if not closed & bit] for row in self.rows]
        work += len(self.weight)*2
        paid = [0]

        def refute(u, mask):
            nonlocal work
            self.nodes += 1
            work += 3+len(rows[u])*2
            pos = len(paid)
            for v, w, bit in rows[u]:
                if not mask & bit:
                    continue
                new = paid[-1]+w
                child = mask ^ bit
                if new >= optimum:
                    continue
                if child:
                    first, second = self.bounds[v, child]
                    work += 4
                    if new+(first if first[1] != w else second)[0] >= optimum:
                        continue
                for start in range(pos-2, -1, -2):
                    work += 3
                    middle = (start+pos)//2
                    if new-paid[middle] == paid[middle]-paid[start]:
                        break
                else:
                    require(child != 0, 'cheaper route exists')
                    paid.append(new)
                    refute(v, child)
                    paid.pop()
        refute(0, (1 << n)-1)
        self.work += work
