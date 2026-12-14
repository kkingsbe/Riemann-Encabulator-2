"""Bounded extraction of recurring elimination traces on residual matrices."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations
from math import gcd

from ..library import digest
from ...deductions.algebra import cancel
from .checker import MAX_ROWS, SOURCE, certify
from .rules import Fact, apply, normalize
from .synthesis import canonical, synthesize

ROW_LIMIT = 6
PAIR_LIMIT = 640
BEAM = 12


def sources(matrix):
    return [Fact(SOURCE, (i,), (), normalize(r)) for i, r in sorted(matrix.items())
            if 3 <= len(r) <= ROW_LIMIT]


def binding(matrix, a, b, work):
    """Identify a prospective block from two *actual* consequences in the trace."""
    if len(a.row) == 1 or len(b.row) == 1:
        return None
    common = a.row.keys() & b.row.keys()
    work['overlap'] += min(len(a.row), len(b.row))
    if len(common) < 2 or len(a.row)+len(b.row)-2*len(common) > 3:
        return None
    ids = tuple(sorted(set(a.ids+b.ids)))
    if not max(len(a.ids), len(b.ids)) < len(ids) <= MAX_ROWS:
        return None
    eliminated = set(a.pivots+b.pivots)
    if len(eliminated) != len(ids)-2 or eliminated & (a.row.keys() | b.row.keys()):
        return None
    # A repeated ratio can cancel more than one position. Choose the smallest pivot on ties.
    groups = defaultdict(list)
    for j in sorted(common):
        x, y = a.row[j], b.row[j]
        d = gcd(x, y)*(1 if x > 0 else -1)
        groups[x//d, y//d].append(j)
        work['ratio'] += 2
    slots = min(groups.values(), key=lambda v: (-len(v), v[0]))
    width = len(a.row)+len(b.row)-len(common)-len(slots)
    if not 1 <= width <= 3 or width >= max(len(a.row), len(b.row)):
        return None
    pivots = tuple(sorted(eliminated | {slots[0]}))
    masks = tuple(sum(1 << i for i, k in enumerate(ids) if p in matrix[k]) for p in pivots)
    work['binding'] += len(ids)*len(pivots)
    shape, perm, cols = canonical(masks)
    return shape, tuple(ids[i] for i in perm), tuple(pivots[i] for i in cols), width


@dataclass
class Trace:
    fact: Fact
    coeff: list
    parents: tuple

    def record(self):
        f = self.fact
        return dict(key=f.producer, ids=list(f.ids), pivots=list(f.pivots),
                    weights=self.coeff, result=[list(t) for t in f.signature()],
                    inputs=[list(p) for p in self.parents])


def walk(matrix, book, work, *, pool=None, pair_limit=PAIR_LIMIT, direct=False):
    """Only previously admitted formulas can produce new inputs in this generation.

    The same matcher serves deployment, where pool=None forbids synthesis.
    """
    base = sources(matrix)
    work['scan'] += len(matrix)+sum(len(f.row) for f in base)
    known, frontier, traces = set(f.signature() for f in base), base, []
    facts = []
    highest = max(book.depths.values()) + int(pool is not None)
    for _ in range(highest):
        pending = {}
        pairs = ((a, b) for b in frontier for a in facts)
        def candidates():
            yield from combinations(frontier, 2)
            yield from pairs
        for index, (a, b) in enumerate(candidates()):
            if index >= pair_limit:
                break
            work['pairs'] += 1
            match = binding(matrix, a, b, work)
            if match is None:
                continue
            masks, ids, pivots, width = match
            parents = tuple(sorted((a.producer, b.producer)))
            if direct:
                p, = set(pivots)-set(a.pivots)-set(b.pivots)
                out, price = cancel(a.row, b.row, p)
                work['combine'] += price
                f = Fact('direct', ids, pivots, normalize(out))
                sig = f.signature()
                if sig not in known:
                    pending.setdefault(sig, Trace(f, [], (a.ids, b.ids)))
                continue
            key = book.dispatch.get(masks)
            if key is not None:
                body = book.records[key]
                if tuple(body['parents']) != parents:
                    continue
            elif pool is not None:
                ident = masks, parents
                if ident not in pool:
                    proposal = synthesize(masks, parents)
                    if proposal:
                        work['proof'] += certify(proposal, book.records)*len(masks)
                        pool[ident] = digest(proposal), proposal
                    else:
                        pool[ident] = None
                if not pool[ident]:
                    continue
                key, body = pool[ident]
            else:
                continue
            hit = apply(body, matrix, ids, pivots, work)
            if not hit:
                continue
            row, coeff = hit
            if len(row) != width:
                continue
            fact = Fact(key, ids, pivots, row)
            sig = fact.signature()
            if sig in known:
                continue
            trace = Trace(fact, coeff, (a.ids, b.ids))
            if key not in book.records:
                traces.append(trace)
                continue
            pending.setdefault(sig, trace)
        facts.extend(frontier)
        frontier = []
        for sig in sorted(pending, key=lambda s: (len(s), s))[:BEAM]:
            trace = pending[sig]
            known.add(sig)
            traces.append(trace)
            frontier.append(trace.fact)
        if not frontier:
            break
    return traces


def discover(cases, book, keep=3, *, pair_limit=PAIR_LIMIT):
    """Count distinct effects per field, never duplicate derivations of the same row."""
    pool, work, effects, witnesses = {}, Counter(), defaultdict(set), {}
    for tag, matrix in cases:
        traces = walk(matrix, book, work, pool=pool, pair_limit=pair_limit)
        old = {t.fact.signature() for t in traces if t.fact.producer in book.records}
        for t in traces:
            k = t.fact.producer
            if k not in book.records and t.fact.signature() not in old:
                effects[k].add((tag, t.fact.signature()))
                witnesses.setdefault(k, dict(case=tag, **t.record()))
    eligible = []
    for record in pool.values():
        if record is None:
            continue
        key, body = record
        results = effects[key]
        count = len({tag for tag, _ in results})
        supports = len({tag.rsplit('/', 1)[0] for tag, _ in results})
        if supports < 2:
            continue
        sizes = [sum(len(sig) == w for _, sig in results) for w in (1, 2, 3)]
        if not sum(sizes[:2]):
            continue
        score = sum(x*y for x, y in zip(sizes, [4, 2, 1]))
        eligible.append(dict(key=key, body=body, cases=count, supports=supports, sizes=sizes, score=score,
                             witness=witnesses[key]))
    chosen, seen = [], set()
    for c in sorted(eligible, key=lambda e: (-e['score'], -e['cases'], e['key'])):
        masks = tuple(c['body']['masks'])
        if masks not in seen and len(chosen) < keep:
            chosen.append(c)
            seen.add(masks)
    return dict(admitted=chosen, proposals=len(pool), eligible=len(eligible), work=dict(work))
