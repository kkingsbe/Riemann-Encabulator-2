"""Preflight gate for the closed-loop draft. It fits nothing and reads no assessment label.

The interpreter, row charges and proof basis are those of Study 8H-C, extended from four
leaves to any chain length. A token is (i, j, check) on the leaves i to j-1 of a chain.
"""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import gzip
import json
from pathlib import Path
from random import Random

from ..codes.truth import REPS
from ..conjectures.domain import DEV, leaves, read, validate_leaves
from ..conjectures.evidence import join
from ..depth.audit import native
from ..operations.compiler import prior, registry
from ..operations.domain import count, select
from ..operations.engine import CHARGE, compose, essential, premise, support
from ..scaling.policy import canonical, digest, require

HERE = Path(__file__).resolve().parent
OUT = HERE/'results'
NAMES = 'ABCDEFGH'
# Families already used for development in Studies 8H-B and 8H-C. A pilot reveals no others.
SEEN = DEV - {72}
LIMITS = dict(completions=30, families=4, effect=0.05, sweeps=100)


def intervals(n):
    """Proper contiguous intervals by increasing length, then position."""
    return [(i, i+m) for m in range(2, n) for i in range(n-m+1)]


def cut(i, j):
    """Balanced build point. A tie goes to the more aligned position, as in 8H-C."""
    return min(range(i+1, j), key=lambda m: (abs(2*m-i-j), -(m & -m), m))


def show(token):
    i, j, check = token
    return NAMES[i:j]+'/'+check


def tokens(n, laws):
    """Checks the supplied calculus justifies. Coverage transfers only to a suffix."""
    out = {}
    for i, j in intervals(n):
        out[i, j, 'E'] = ()
        if j == n:
            out[i, j, 'T'] = ()
        out[i, j, 'W'] = tuple(laws['suffix' if j == n else 'prefix']['proven'])
    return out


def controls(n):
    """Fixed programs frozen in the draft protocol, for every chain length."""
    nested = []
    for m in range(2, n):
        nested += [(i, i+m, 'E') for i in range(n-m+1)] + [(n-m, n, 'T')]
    return dict(direct=[], outer=[(0, n-1, 'E'), (1, n, 'E'), (1, n, 'T')], nested=nested)


def chains(shape, sources, within=None, exclude=frozenset()):
    """Aligned leaf blocks by literal directed pair. No composition is evaluated."""
    edges, out, groups = defaultdict(list), defaultdict(list), defaultdict(list)
    for i, (k, _, r, t) in enumerate(leaves()):
        if {REPS[r], REPS[t]} & set(exclude) or (within is not None and
                                                  not {REPS[r], REPS[t]} <= set(within)):
            continue
        edges[k, r, t].append(i)
    for (k, r, t), ids in sorted(edges.items()):
        out[k, r].append((t, ids))

    def extend(first, rule, block):
        if len(block) == len(shape):
            if REPS[first] != REPS[rule]:
                groups[first, rule].append(tuple(block))
            return
        for t, ids in out[shape[len(block)], rule]:
            extend(first, t, block+[ids])

    for k, r in sorted(out):
        if k == shape[0] and REPS[r] in sources:
            extend(r, r, [])
    return dict(sorted(groups.items()))


def sample(shape, seed, cap, sources, within=None, exclude=frozenset()):
    """At most cap chains per directed pair, drawn without replacement in a seeded order."""
    paths, population = [], 0
    rng = Random(digest([list(shape), seed, 'loop']))
    for blocks in chains(shape, sources, within, exclude).values():
        n = sum(map(count, blocks))
        population += n
        paths.extend(select(blocks, sorted(rng.sample(range(n), cap)) if n > cap else range(n)))
    require(len(set(paths)) == len(paths), 'duplicate chain')
    return paths, population


@lru_cache(8192)
def table(chain):
    """Composition is associative, so any grouping gives the table of an interval."""
    if len(chain) == 1:
        return premise(chain[0])
    return compose(table(chain[:-1]), premise(chain[-1]))


@lru_cache(None)
def feature(chain):
    h = table(chain)
    return len(h), essential(h), support(h, 3) == 255, support(h, 4)


def measure(paths):
    """Evidence rows [chain, final code, width, features of every proper interval]."""
    bank = leaves()
    validate_leaves({i for path in paths for i in path})
    fn, rows = native(), []
    for path in paths:
        path = tuple(path)
        n = len(path)
        require(all(bank[a][3] == bank[b][2] for a, b in zip(path, path[1:])) and
                REPS[bank[path[0]][2]] != REPS[bank[path[-1]][3]], 'alignment or classes')
        m = cut(0, n)
        code, h = join(fn, table(path[:m]), table(path[m:]), bank[path[0]][2], bank[path[-1]][3])
        rows.append([list(path), code, len(h).bit_length()-1,
                     [list(feature(path[i:j])) for i, j in intervals(n)]])
    return rows


def adopt(data):
    """Read the stored 8H-C development evidence as four-leaf rows without recomputing it."""
    names = [NAMES[i:j] for i, j in intervals(4)]
    return [[path, code, (flags['AB'][0]*flags['CD'][0]//2).bit_length()-1,
             [flags[s] for s in names]] for path, code, _, flags in data['rows']]


def bits(values):
    return int(''.join('1' if v else '0' for v in reversed(list(values))) or '0', 2)


class Panel:
    """Exact work of every program on one shape, using the 8H-C row charges."""

    def __init__(self, rows, laws):
        require(rows, 'empty panel')
        self.n = n = len(rows[0][0])
        self.k = rows[0][2]
        self.count = len(rows)
        self.parts = intervals(n)
        self.size = {part: rows[0][3][x][0] for x, part in enumerate(self.parts)}
        require(all(len(r[0]) == n and r[2] == self.k and
                    [f[0] for f in r[3]] == list(self.size.values()) for r in rows), 'mixed shapes')
        self.size[0, n] = 0  # The terminal bill builds the complete table.
        self.tokens = tokens(n, laws)
        self.all = (1 << self.count)-1
        self.good = bits(r[1] == 0 for r in rows)
        self.fast = bits(r[1] == 1 for r in rows)
        self.codes = dict(sorted(Counter(r[1] for r in rows).items()))
        self.passing = {}
        for token, masks in self.tokens.items():
            x, check = self.parts.index(token[:2]), token[2]
            self.passing[token] = bits(
                all(r[3][x][3] & m for m in masks) if check == 'W' else
                r[3][x][1 if check == 'E' else 2] for r in rows)
        bank = leaves()
        solved = [(bank[r[0][0]][2], bank[r[0][-1]][3]) for r in rows if r[1] == 0]
        self.sources = sorted({REPS[a] for a, _ in solved})
        self.relations = sorted({(REPS[a], REPS[b]) for a, b in solved})
        self.unsound = [t for t in self.tokens if self.good & ~self.passing[t]]

    def build(self, part, built=frozenset()):
        """Rows to build an interval given those already built. Leaves are free."""
        i, j = part
        if j-i == 1 or part in built:
            return 0, built
        m = cut(i, j)
        a, built = self.build((i, m), built)
        b, built = self.build((m, j), built)
        return a+b+self.size[part], built | {part}

    def price(self, token):
        return CHARGE[token[2]]*self.size[token[:2]] + len(self.tokens[token])

    def finish(self, live, built):
        extra, _ = self.build((0, self.n), built)
        return (live.bit_count()*(extra + (2 << self.k)) +
                (8 << self.k)*(live & ~self.fast).bit_count())

    def run(self, order):
        """Total work and surviving paths. Every survivor pays the unchanged final check."""
        live, spent, built = self.all, 0, frozenset()
        for token in order:
            extra, built = self.build(token[:2], built)
            spent += live.bit_count()*(extra + self.price(token))
            live &= self.passing[token]
        return spent + self.finish(live, built), live

    def work(self, order):
        total, live = self.run(order)
        require(not self.good & ~live, 'a justified check lost a valid path')
        return total

    def greedy(self):
        """Conventional optimizer. Insert the best check anywhere until none lowers work."""
        order, best = [], self.work([])
        while True:
            trials = [(self.work(order[:p]+[t]+order[p:]), p, t) for t in self.tokens
                      if t not in order and t not in self.unsound for p in range(len(order)+1)]
            if not trials or min(trials)[0] >= best:
                return order, best
            best, p, t = min(trials)
            order.insert(p, t)

    def bound(self):
        """No program stops a path for less than its cheapest single stopping event."""
        events = [(self.build(t[:2])[0] + self.price(t), self.all & ~self.passing[t])
                  for t in self.tokens if t not in self.unsound]
        base = self.build((0, self.n))[0]
        events += [(base + (2 << self.k), self.fast), (base + (10 << self.k), self.all)]
        left, total = self.all, 0
        for cost, hit in sorted(events, key=lambda e: e[0]):
            total += cost*(left & hit).bit_count()
            left &= ~hit
        return total

    def best(self, cap=6, limit=1 << 20, start=()):
        """Least work over programs of at most cap checks, by branch and bound."""
        cheap = sorted([(self.price(t), self.all & ~self.passing[t]) for t in self.tokens] +
                       [(2 << self.k, self.fast), (10 << self.k, self.all)], key=lambda e: e[0])
        usable = [t for t in self.tokens if t not in self.unsound]
        state = dict(nodes=0, work=self.work([]), order=())
        for order in start:
            if len(order) <= cap and self.work(list(order)) < state['work']:
                state.update(work=self.work(list(order)), order=tuple(order))

        def floor(live):
            total = 0
            for cost, hit in cheap:
                total += cost*(live & hit).bit_count()
                live &= ~hit
            return total

        def visit(order, live, spent, built):
            state['nodes'] += 1
            total = spent + self.finish(live, built)
            if total < state['work']:
                state.update(work=total, order=order)
            if len(order) == cap or state['nodes'] >= limit or spent+floor(live) >= state['work']:
                return
            moves = []
            for t in usable:
                after = live & self.passing[t]
                if t in order or after == live:
                    continue  # A check that stops nothing only adds its own charge.
                extra, grown = self.build(t[:2], built)
                bill = extra + self.price(t)
                moves.append((bill/(live.bit_count()-after.bit_count()), t, after, bill, grown))
            for _, t, after, bill, grown in sorted(moves, key=lambda m: m[:2]):
                visit(order+(t,), after, spent+live.bit_count()*bill, grown)

        visit((), self.all, 0, frozenset())
        return dict(work=state['work'], order=list(state['order']), nodes=state['nodes'],
                    exhaustive=state['nodes'] < limit, cap=cap)

    def evidence(self):
        """Development bill of 8H-C, without the programs a later search would score."""
        per = (1+sum(CHARGE.values()))*sum(self.size[p] for p in self.parts)
        final = self.count*(2 << self.k) + (8 << self.k)*(self.count-self.fast.bit_count())
        return self.count*per + final + self.count*sum(len(m) or 1 for m in self.tokens.values())


def analyse(rows, laws, cap=6, limit=1 << 20):
    """Headroom is measured to the exact optimum. The oracle bound is only a ceiling."""
    panel = Panel(rows, laws)
    plans = controls(panel.n)
    fixed = {name: panel.work(order) for name, order in plans.items()}
    order, greedy = panel.greedy()
    reference = panel.best(cap, limit, plans.values())
    optimum = panel.best(len(panel.tokens), limit, [order, *plans.values()])
    floor = panel.bound()
    strongest = min(min(fixed.values()), greedy)
    require(floor <= optimum['work'] <= min(strongest, reference['work']) and
            reference['work'] <= fixed['direct'], 'bound order')
    target = optimum['work'] if optimum['exhaustive'] else floor
    for found in (reference, optimum):
        found['order'] = list(map(show, found['order']))
    return dict(leaves=panel.n, width=panel.k, paths=panel.count, codes=panel.codes,
                completions=panel.good.bit_count(), sources=panel.sources,
                relations=list(map(list, panel.relations)), unsound=list(map(show, panel.unsound)),
                rejects={show(t): (panel.all & ~panel.passing[t]).bit_count()
                         for t in panel.tokens},
                fixed=fixed, best_fixed=min(fixed, key=lambda a: (fixed[a], a)),
                greedy=dict(work=greedy, order=list(map(show, order))),
                reference=reference, optimum=optimum, bound=floor, target=target,
                basis='optimum' if optimum['exhaustive'] else 'bound',
                headroom=(strongest-target)/strongest, ceiling=(strongest-floor)/strongest,
                over_fixed=(min(fixed.values())-target)/min(fixed.values()),
                over_conventional=(greedy-target)/greedy,
                evidence=panel.evidence(), digest=digest(rows))


def decide(development, calibration, limits=LIMITS):
    """Three stop conditions. Pass panels keyed by chain length."""
    need = dict(LIMITS, **limits)
    groups = [*development.values(), *calibration.values()]
    reach = all(g['completions'] >= need['completions'] and len(g['sources']) >= need['families']
                for g in groups)
    sound = not any(g['unsound'] for g in groups)
    head = all(g['headroom'] >= need['effect'] for g in development.values() if g['leaves'] > 3)
    synthesis = sum(g['evidence'] for g in development.values())
    last = calibration[max(calibration)]
    saving = min(last['fixed'].values()) - last['target']
    even = synthesis/saving if saving > 0 else None
    paid = even is not None and 2*even <= need['sweeps']
    return dict(limits=need, sound=sound, reach=reach, headroom=head, synthesis=synthesis,
                saving_per_sweep=saving, break_even_sweeps=even, amortization=paid,
                proceed=sound and reach and head and paid)


def laws():
    model = prior()
    registry(model)
    return model['laws']


def pilot(out, cap, seed, search_cap, limit):
    """Already-seen families only. The same panel stands in for calibration."""
    out.mkdir(parents=True, exist_ok=True)
    basis, panels = laws(), {}
    stored = HERE/'../operations/results'
    with gzip.open(stored/'development.json.gz') as f:
        data = json.load(f)
    require(digest(data) == read(stored/'fit.json')['development'], '8H-C evidence binding')
    for n, source in ((3, 'measured'), (4, '8H-C development'), (5, 'measured')):
        if n == 4:
            rows, population = adopt(data), len(data['rows'])
        else:
            paths, population = sample((4,)*n, seed, cap, SEEN, SEEN)
            rows = measure(paths)
            with gzip.open(out/('pilot%d.json.gz' % n), 'wb') as f:
                f.write(canonical(rows))
        panels[n] = dict(analyse(rows, basis, search_cap, limit), population=population,
                         source=source, shape=[4]*n)
        print(n, 'leaves', panels[n]['paths'], 'paths', panels[n]['completions'], 'valid',
              'headroom %.4f' % panels[n]['headroom'], flush=True)
    report = dict(status='pilot on already-seen families, not the lock-time gate',
                  families=sorted(SEEN), seed=seed, cap=cap, panels=panels,
                  decision=decide(panels, {5: panels[5]}))
    with (out/'pilot.json').open('w', encoding='utf8', newline='\n') as f:
        json.dump(report, f, indent=2, sort_keys=True)
        f.write('\n')
    print('Decision', {k: v for k, v in report['decision'].items() if k != 'limits'})
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode', choices=['pilot'])
    ap.add_argument('--out', type=Path, default=OUT)
    ap.add_argument('--cap', type=int, default=1024, help='chains per directed pair')
    ap.add_argument('--seed', default='loop-pilot')
    ap.add_argument('--checks', type=int, default=6, help='reference program length')
    ap.add_argument('--nodes', type=int, default=1 << 20)
    args = ap.parse_args()
    pilot(args.out.resolve(), args.cap, args.seed, args.checks, args.nodes)


if __name__ == '__main__':
    main()
