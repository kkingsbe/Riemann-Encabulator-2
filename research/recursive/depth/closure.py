"""Breadth first saturation. Only exact equality of complete maps merges proofs."""
from collections import Counter, defaultdict
import gzip
import json
from time import perf_counter_ns

from ..codes.truth import REPS
from ..scaling.bank import CATALOGUE
from ..scaling.policy import require
from .symbolic import Diagram, MAX_WIDTH, Capacity

BUDGET = 125_000


def catalogue():
    with gzip.open(CATALOGUE) as f:
        rows = sorted(tuple(row) for row in json.load(f)['catalogue'])
    require(len(rows) == len(set(rows)) == 512, 'base catalogue')
    return rows


def eligible(nodes, cut):
    """Each new ordered join once. A new row on the right needs an older left row."""
    sources, targets = defaultdict(list), defaultdict(list)
    for i, m in enumerate(nodes):
        sources[m.r].append(i)
        if i < cut:
            targets[m.t].append(i)
    for i in range(cut, len(nodes)):
        a = nodes[i]
        for j in sources[a.t]:
            if REPS[a.r] != REPS[nodes[j].t]:
                yield i, j
        for j in targets[a.r]:
            if REPS[nodes[j].r] != REPS[a.t]:
                yield j, i


class Engine:
    """Keep accepted functions in the bank and discard scratch space periodically."""

    def __init__(self, rows):
        self.bank = Diagram()
        self.nodes = [self.bank.admit(*row) for row in rows]
        self.index = {m: i for i, m in enumerate(self.nodes)}
        require(len(self.index) == len(rows), 'duplicate input')
        self.reset()

    def reset(self):
        self.tmp = Diagram()
        self.inward, self.outward = {}, {}
        self.age = 0

    def try_pair(self, i, j):
        if self.age >= 256 or len(self.tmp.ops) > 180_000 or len(self.tmp.nodes) > 180_000:
            self.reset()
        d = self.tmp
        self.age += 1
        a, b = [d.copy(self.bank, self.nodes[z], self.inward) for z in (i, j)]
        before = d.work
        c, reason = d.join(a, b)
        work = d.work - before
        if reason != 'valid':
            return reason, -1, work
        child = self.bank.copy(d, c, self.outward)
        index = self.index.get(child)
        if index is not None:
            return 'duplicate', index, work
        index = len(self.nodes)
        self.index[child] = index
        self.nodes.append(child)
        return 'new', index, work


def close(rows, *, frozen=False, budget=BUDGET, width=MAX_WIDTH, report=False):
    require(0 < width <= MAX_WIDTH and budget >= 0, 'limits')
    start = perf_counter_ns()
    engine = Engine(rows)
    nodes = engine.nodes
    setup = perf_counter_ns() - start
    cut = total = 0
    generations, times = [], []
    while True:
        start = perf_counter_ns()
        upper = len(nodes)
        log = []
        stop = None
        # The proposal stream is a pure function of the frozen beginning of this wave.
        for i, j in eligible(nodes[:upper], cut):
            if total >= budget:
                stop = 'budget'
                break
            if nodes[i].k + nodes[j].k - 1 > width:
                stop = 'width'
                break
            try:
                result, dest, work = engine.try_pair(i, j)
            except Capacity as exc:
                stop = str(exc)
                break
            log.append([i, j, result, dest, work])
            total += 1
        times.append(perf_counter_ns() - start)
        generations.append(log)
        if report:
            print(len(generations), len(nodes), dict(Counter(x[2] for x in log)),
                  'max width', max(m.k for m in nodes), 'seconds', round(times[-1]/1e9, 3),
                  'bank nodes', len(engine.bank.nodes), flush=True)
        if stop or frozen or upper == len(nodes):
            break
        cut = upper
    reason = stop or ('frozen' if frozen else 'closed')
    return dict(maps=[engine.bank.statement(m) for m in nodes], waves=generations,
                stop=reason), dict(setup=setup, waves=times)


def intervention(maps, proofs, n):
    """Solve all leave-one-rule-pair-out interventions at once with bit sets."""
    keys = [(r, t) for _, r, t, _ in maps]
    pairs = sorted(set(keys[:n]))
    bits = {pair: 1 << i for i, pair in enumerate(pairs)}
    all_cases = (1 << len(pairs)) - 1
    available = [all_cases ^ bits[p] for p in keys[:n]] + [0] * (len(keys)-n)
    recovered = defaultdict(int)
    for x in sorted(range(n, len(keys)), key=lambda i: maps[i][0]):
        for a, b in proofs[x]:
            available[x] |= available[a] & available[b]
        recovered[keys[x]] |= available[x]
    return [list(p) for p in pairs if bits[p] & recovered[p]]


def summarize(result, n):
    maps = result['maps']
    pairs, families, problems = set(), set(), set()
    def credit(lo, hi):
        old = len(pairs), len(families), len(problems)
        for k, r, t, _ in maps[lo:hi]:
            pairs.add((r, t))
            families.add((REPS[r], REPS[t]))
            problems.add((k, r, t))
        return dict(pairs=len(pairs)-old[0], families=len(families)-old[1],
                    problems=len(problems)-old[2])

    base = credit(0, n)
    depths = [0]*n
    first = [None]*n
    parents = defaultdict(list)
    seeds = [1]*n
    previous = 0
    stats = []
    for g, log in enumerate(result['waves'], 1):
        end = len(depths)
        counts = Counter()
        productive, reached = set(), set()
        for i, j, reason, dest, work in log:
            require(0 <= i < end and 0 <= j < end and max(depths[i], depths[j]) == g-1,
                    'generation')
            counts[reason] += 1
            counts['work'] += work
            if dest < 0:
                continue
            parents[dest].append((i, j))
            if reason == 'new':
                require(dest == len(depths), 'index')
                depths.append(g)
                first.append([i, j])
                seeds.append(seeds[i]+seeds[j])
            if dest >= end:
                productive.update(x for x in (i, j) if x >= previous)
                reached.add(dest)
        hi = len(depths)
        require(len(reached) == hi-end, 'discovery mismatch')
        sizes = [x[0] for x in maps[end:hi]]
        stats.append(dict(g=g, frontier=end-previous, attempts=len(log),
                          new=hi-end, duplicate=counts['duplicate'], productive=len(productive),
                          endpoint=counts['endpoint'], triple=counts['triple'], work=counts['work'],
                          max_width=max(sizes, default=None), max_leaves=max(seeds[end:hi], default=0),
                          recovered=intervention(maps[:hi], parents, n), **credit(end, hi)))
        previous = end
    require(len(maps) == len(depths), 'unused maps')
    # Every parent has strictly smaller width, even for a later alternative proof.
    longest = [0]*len(maps)
    path = [None]*len(maps)
    for x in sorted(range(n, len(maps)), key=lambda i: maps[i][0]):
        for i, j in parents[x]:
            require(max(maps[i][0], maps[j][0]) < maps[x][0], 'non-increasing width')
            h = 1 + max(longest[i], longest[j])
            if h > longest[x]:
                longest[x], path[x] = h, [i, j]
    def witness(dest, tree):
        keep = {}
        def trace(x):
            if x in keep:
                return
            if tree[x]:
                for p in tree[x]:
                    trace(p)
            keep[x] = [x, maps[x], tree[x]]
        trace(dest)
        return list(keep.values())

    original = {(r, t) for _, r, t, _ in maps[:n]}
    initial = n+stats[0]['new']
    frozen = {(r, t) for _, r, t, _ in maps[:initial]}
    return dict(base=base, inputs=n, stop=result['stop'], total=len(maps), waves=stats,
                attempts=sum(x['attempts'] for x in stats), width=max(x[0] for x in maps),
                max_first=max(depths), max_depth=max(longest), pairs=len(pairs),
                families=len(families), problems=len(problems),
                new_pairs=sorted(map(list, pairs-original)), extra_pairs=sorted(map(list, pairs-frozen)),
                deepest=witness(max(range(len(maps)), key=lambda i: (longest[i], maps[i][0])), path),
                widest=witness(max(range(len(maps)), key=lambda i: maps[i][0]), first))
