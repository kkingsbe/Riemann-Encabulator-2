"""One public cost ledger per field, including failures and full fallbacks."""
from functools import lru_cache
from .fields import GROUPS, generate, monomials, require
from .language import pack
from .solver import inputs, solve

METHODS = ('dense', 'sparse', 'peel')


@lru_cache(None)
def restrict(d, known, mask):
    """Project the selector after choosing representatives modulo known powers."""
    terms = monomials(d)
    return pack(mask >> i & 1 for i, a in enumerate(terms) if not known or a[1:] != (0, 0))


def subspace(terms, mask):
    return [a for i, a in enumerate(terms) if mask >> i & 1]


def measure(seed, specs):
    panels = {g: [] for g in GROUPS}
    for case, planted in generate(seed):
        field, terms = inputs(case)
        d = case['degree']
        n = len(terms)
        # The verifier receives the field, degree and known integral only.
        full = {m: solve(field, terms, m) for m in METHODS}
        exists = bool(full['dense']['answer'])
        require(all(bool(rec['answer']) == exists for rec in full.values()), 'control mismatch')
        require(not planted or exists, 'missed construction')
        masks = {restrict(d, bool(case['known']), sig[d-4]) for sig, size in specs.values()}
        probes = {}
        for mask in sorted(masks):
            rec = (full['peel'] if mask == (1 << n)-1 else
                   solve(field, subspace(terms, mask), 'peel'))
            require(exists or not rec['answer'], 'unexpected witness')
            probes[str(mask)] = rec
        panels[case['group']].append(dict(case=case, n=n, exists=exists, full=full,
                                          probes=probes, planted=planted))
    return panels


def cost(row, sig, size):
    case = row['case']
    mask = restrict(case['degree'], bool(case['known']), sig[case['degree']-4])
    result = row['probes'][str(mask)]
    work = row['n']*size+result['work']
    if not result['answer'] and mask != (1 << row['n'])-1:
        work += row['full']['peel']['work']
    return work


def score(rows, costs):
    """An infeasible field pays for proving absence, never earns a positive solve."""
    hits = [sum(bool(r['exists'] and c <= m*r['n']**2) for r, c in zip(rows, costs))
            for m in (1, 2, 4)]
    return dict(work=sum(costs), solves=hits[1], sensitivity=hits)
