"""Upper bounds for early rejection on the two public Loop 5 trajectories."""
from collections import Counter
from copy import deepcopy
from functools import lru_cache
import gzip
import json

from ..library import digest, require
from ..scheduling.scheduler import Scheduler
from ..scheduling.study import OUT, read
from ...integrals.audit import P, reduce_rows
from ...integrals.solver import inputs


def matching(rows):
    """Does a matching cover all rows in the nonzero pattern?"""
    assigned = {}

    def find(i, seen):
        for j in rows[i]:
            if j not in seen:
                seen.add(j)
                if j not in assigned or find(assigned[j], seen):
                    assigned[j] = i
                    return True
        return False

    return all(find(i, set()) for i in sorted(range(len(rows)), key=lambda k: len(rows[k])))


def lower_bound(rows):
    """Minimum support of a nonzero modular left relation, or infinity as n+1.

    A primitive integer relation remains nonzero modulo P. Its support can only
    shrink. In dimension two each nonzero coordinate form vanishes on one line.
    Larger nullspaces receive the conservative lower bound one.
    """
    n = len(rows)
    cols = [{} for _ in range(n+1)]
    for i, row in enumerate(rows):
        for j, a in row.items():
            cols[j][i] = a
    pivots = reduce_rows(cols)
    free = sorted(set(range(n))-pivots.keys())
    if not free:
        return n+1
    if len(free) > 2:
        return 1
    forms = [(0, 0) for _ in rows]
    forms[free[0]] = (1, 0)
    if len(free) == 2:
        forms[free[1]] = (0, 1)
    for i in sorted(pivots, reverse=True):
        forms[i] = tuple(-sum(v*forms[j][k] for j, v in pivots[i].items() if i != j) % P
                         for k in (0, 1))
    nonzero = [(a, b) for a, b in forms if a or b]
    if len(free) == 1:
        return len(nonzero)
    lines = Counter(b*pow(a, -1, P) % P if a else P for a, b in nonzero)
    return len(nonzero)-max(lines.values())


@lru_cache(1)
def prior():
    data = json.loads(gzip.decompress((OUT/'proofs.json.gz').read_bytes()))
    require(digest(data) == read(OUT/'summary.json')['evidence'], 'source drift')
    return data


def measure(order):
    batch = prior()[order]
    s = Scheduler('no_inherit', -1)
    count = Counter()
    failures = []
    for i, (e, receipt) in enumerate(zip(batch['entries'], batch['runs']['no_inherit'], strict=True), 1):
        t = receipt['attempt']
        case = e['case']
        count['work'] += receipt['work']
        if t and t['answer'] is None:
            program = deepcopy(s.table[t['key']].program)
            rows = program.assemble(inputs(case)[0], Counter())
            bound = lower_bound(rows)
            pattern = not matching(rows)
            count['failures'] += 1
            count['failed_work'] += t['work']
            count['fallback_work'] += receipt['charges']['cold']
            if pattern:
                count['structural'] += 1
                count['structural_work'] += t['work']
            for size in (2, 8, 12, 20, 32, 54):
                if bound <= min(size, len(rows)):
                    count['up_to_'+str(size)] += t['work']
            # No inspection of assembled rows can claw back the build or compilation.
            if bound <= len(rows):
                count['after_assembly'] += t['work']-sum(t['charges'].get(k, 0)
                                                         for k in ('build', 'compile'))
            failures.append(dict(event=i, bound=bound, structural=pattern,
                                 rows=len(rows), work=t['work'], cause=t['outcome']))
        require(s.process(case) == receipt, 'old trajectory changed')
    return dict(counts=dict(count), failures=failures)


def screen():
    data = {k: measure(k) for k in ('mixed', 'clustered')}
    for group in data.values():
        c = group['counts']
        require(20*max(c['structural_work'], c['up_to_12']) < c['work'], 'review small guards')
        require(20*c['fallback_work'] > c['work'], 'no room to replace fallback')
    return data
