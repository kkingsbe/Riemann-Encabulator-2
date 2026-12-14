"""Compile the conjectures to short ordered filters and count charged row checks."""
from collections import defaultdict
from itertools import permutations

import numpy as np

from ..codes.truth import REPS
from ..scaling.policy import require, digest
from .domain import leaves
from .evidence import unpack

SIDES = ('prefix', 'suffix')
TOKENS = tuple(a+b for a in 'PS' for b in 'ETW')
PROGRAMS = [p for n in range(4) for p in permutations(TOKENS, n)
            if not any(a+'T' in p and a+'W' in p for a in 'PS')]
BUDGET = 24


def mask_pass(words, clauses):
    return all(words & c for c in clauses)


class Panel:
    """Vectorized pairing. Labels affect bills for final checks, never filter inputs."""

    def __init__(self, evidence, laws):
        halves = unpack(evidence)
        self.rows = evidence['paths']
        self.n = len(self.rows)
        self.good = np.array([x[4] == 0 for x in self.rows])
        self.width = np.array([x[3] for x in self.rows], dtype=np.int64)
        self.limit = BUDGET * (1 << self.width)
        self.terminal = np.array([(10 if code == 0 else 2 if code == 1 else 6) << k
                                  for _, _, _, k, code, _ in self.rows], dtype=np.int64)
        self.size, self.flags = {}, {}
        for j, tag in enumerate('PS'):
            h = [halves[tuple(row[j:j+2])] for row in self.rows]
            self.size[tag] = np.array([1 << v.width for v in h], dtype=np.int64)
            self.flags[tag+'E'] = np.array([v.low and v.high for v in h])
            self.flags[tag+'T'] = np.array([v.triples == 255 for v in h])
            self.flags[tag+'D'] = np.array([v.distinct for v in h])
            for source in ('empirical', 'proven'):
                clauses = laws[SIDES[j]][source]
                self.flags[tag+'W'+source] = np.array([mask_pass(v.words, clauses) for v in h])
        self.groups = defaultdict(list)
        maps = leaves()
        for j, (a, _, c, k, _, _) in enumerate(self.rows):
            self.groups[k, maps[a][2], maps[c][3]].append(j)

    def simulate(self, program, laws, source='proven'):
        """Compute guard outcomes, then apply the common final verifier bill."""
        cost = np.zeros(self.n, dtype=np.int64)
        alive = np.ones(self.n, dtype=bool)
        built = set()
        if program == 'strict':
            # Either valid grouping suffices. Test class difference before building a table.
            accepted = np.zeros(self.n, dtype=bool)
            for tag in 'PS':
                checking = ~accepted
                cost[checking] += 1
                checking &= self.flags[tag+'D']
                cost[checking] += 2*self.size[tag][checking]
                checking &= self.flags[tag+'E']
                cost[checking] += 4*self.size[tag][checking]
                accepted |= checking & self.flags[tag+'T']
            alive = accepted
        else:
            for token in program:
                tag, test = token
                if tag not in built:
                    cost[alive] += self.size[tag][alive]
                    built.add(tag)
                charge = {'E': 1, 'T': 4, 'W': 8}[test]
                cost[alive] += charge*self.size[tag][alive]
                if test == 'W':
                    cost[alive] += len(laws[SIDES['PS'.index(tag)]][source])
                alive &= self.flags[token+source if test == 'W' else token]
            if not built:
                cost += np.minimum(self.size['P'], self.size['S'])
        cost[alive] += self.terminal[alive]
        return cost, alive


def legal(program, claims):
    for tag, test in program:
        report = claims[SIDES['PS'.index(tag)]]
        needed = {'E': ['low', 'high'], 'T': ['coverage'], 'W': []}[test]
        if not all(key in report['rules'] for key in needed):
            return False
    return True


def tune(panel, laws, claims, source):
    """Same proposals, input order and allowance with or without prior proofs."""
    scores = []
    for program in PROGRAMS:
        cost, alive = panel.simulate(program, laws, source)
        scores.append(dict(program=list(program), missed=int((panel.good & ~alive).sum()),
                           work=int(cost.sum()), permitted=source == 'empirical' or legal(program, claims)))
    best = min((r for r in scores if r['permitted']),
               key=lambda r: (r['missed'], r['work'], len(r['program']), r['program']))
    return dict(best=best, candidates=scores, scored_rows=len(scores)*panel.n)


def arms(fit):
    return dict(direct=([], 'proven'), strict=('strict', 'proven'),
                simple=(['PE'], 'proven'), fixed=(['PE', 'SE', 'ST'], 'proven'),
                learned=(fit['with_proofs']['best']['program'], 'proven'),
                empirical=(fit['without_proofs']['best']['program'], 'empirical'),
                all_claims=(['PE', 'SE', 'PW', 'SW'], 'proven'),
                raw_claims=(['PE', 'SE', 'PW', 'SW'], 'empirical'))


def summary(panel, cost, alive):
    hits = panel.good & alive
    solved = [(r, t) for (_, r, t), ids in panel.groups.items() if hits[ids].any()]
    classes = sorted({(REPS[r], REPS[t]) for r, t in solved})
    missed = np.flatnonzero(panel.good & ~alive)
    return dict(passed=int(alive.sum()), hits=int(hits.sum()), missed=len(missed),
                first_miss=panel.rows[int(missed[0])][:3] if len(missed) else None,
                pairs=[list(x) for x in solved], families=[list(x) for x in classes],
                work=int(cost.sum()), digest=digest([cost.tolist(), alive.astype(int).tolist()]))


def evaluate(evidence, fit, seed, runs=128):
    laws = fit['laws']
    panel = Panel(evidence, laws)
    require(len(set(panel.width.tolist())) == 1, 'heterogeneous panel')
    methods = arms(fit)
    results = {}
    charges, hits = [], []
    for name, (program, source) in methods.items():
        cost, alive = panel.simulate(program, laws, source)
        info = summary(panel, cost, alive)
        if name not in ('empirical', 'raw_claims', 'strict'):
            require(info['missed'] == 0, 'lost witness under certified rule')
        results[name] = info
        charges.append(cost)
        hits.append(alive & panel.good)
    # One fresh work budget per ordered pair and run. Score only fully paid successes.
    charges, hits = np.stack(charges), np.stack(hits)
    rng = np.random.default_rng(int(digest([seed, int(panel.width[0]), 'orders'])[:16], 16))
    total = np.zeros((len(methods), runs), dtype=np.int64)
    by_family = defaultdict(lambda: np.zeros_like(total))
    for (k, r, _), indices in panel.groups.items():
        if not panel.good[indices].any():
            continue
        order = np.array([rng.permutation(indices) for _ in range(runs)])
        spent = np.cumsum(charges[:, order], axis=2)
        solved = np.any((spent <= BUDGET*(1 << k)) & hits[:, order], axis=2)
        total += solved
        by_family[REPS[r]] += solved
    for i, name in enumerate(methods):
        results[name].update(solves=total[i].tolist(), total=int(total[i].sum()),
                             by_source={str(r): int(s[i].sum()) for r, s in by_family.items()})
    info = {k: {tuple(y) for y in x['families']} for k, x in results.items()}
    added = sorted(info['learned'] - info['strict'])
    added_pairs = sorted(set(map(tuple, results['learned']['pairs'])) -
                         set(map(tuple, results['strict']['pairs'])))
    return dict(candidates=panel.n, tasks=len(panel.groups), runs=runs, budget=int(panel.limit[0]),
                added_families=list(map(list, added)), added_pairs=list(map(list, added_pairs)),
                arms=results)
