"""Post-assessment soundness certificate over the entire eight-bit join space."""
from collections import Counter
from functools import lru_cache
from itertools import product

from ..codes.truth import REPS
from ..routing.catalogue import index, joins, lemmas
from ..scaling.policy import digest, require
from ..structural.audit import independent
from ..structural.obstruction import exclude
from .domain import HERE, construct, panels
from .reference import rebuild, slide
from .run import load, save, stream, validate
from .synthesis import HAND, LITERALS, predictions


def words(n):
    return (''.join(row) for row in product('01', repeat=n))


def flip(text, left):
    pos = 0 if left else len(text)-1
    return text[:pos]+str(1-int(text[pos]))+text[pos+1:]


def select(text, mask, left):
    if not left:
        text = text[::-1]
    return ''.join(c for j, c in enumerate(text) if mask >> j & 1)


@lru_cache(None)
def responses(k, f, width, left):
    return {slide(f, k, x) for x in words(k+width-1)
            if slide(f, k, x) != slide(f, k, flip(x, left))}


@lru_cache(None)
def compatible(i, j, mask, left):
    p, f = lemmas()[i][:2]
    q, g = lemmas()[j][:2]
    d = mask.bit_length()
    # Each side is written from the tested endpoint inward.
    before = {select(w, mask, left) for w in responses(p, f, d, left)}
    after = {select(w, mask, left) for w in words(q)
             if slide(g, q, w) != slide(g, q, flip(w, left))}
    return before, after


@lru_cache(None)
def parents(q, g):
    return [(w, int(slide(g, q, w), 2)) for w in words(q+2)]


@lru_cache(None)
def projections(p, f, mask):
    d = mask.bit_length()
    return {select(slide(f, p, w), mask, False) for w in words(p+d-1)}


@lru_cache(None)
def reference_mask(p, f, q, mask):
    d = mask.bit_length()
    available = projections(p, f, mask)
    return {w for w in words(q+2) if all(select(w[a:a+d], mask, False) in available
                                         for a in range(q+3-d))}


def corroborate(i, j, n):
    kind, mask = LITERALS[n]
    p, f = lemmas()[i][:2]
    q, g = lemmas()[j][:2]
    if kind == 'output':
        possible = reference_mask(p, f, q, mask)
        attained = {t for w, t in parents(q, g) if w in possible}
        return sum(1 << t for t in set(range(8))-attained)
    if q < mask.bit_length():
        return 0
    return sum(256 << side for side in (0, 1)
               if set.isdisjoint(*compatible(i, j, mask, bool(side))))


def certificate(out):
    validate(out, 'fit')
    validate(out, 'test')
    frequencies = Counter(tuple(z['model']['induction']['program']) for z in stream(out, 'fit'))
    src, dst, _ = index()
    fresh = set(panels()['transfer'])
    counts, detail, examples = Counter(), [], {}
    for r in sorted(src):
        for t in sorted(dst):
            if REPS[r] == REPS[t]:
                continue
            for i, j in joins(8, r, t):
                pair = r, t
                table = rebuild((i, j))
                require(table == construct((i, j)), 'construction disagreement')
                value, a, b, missing, edges = independent(8, r, t, table)
                require(a+b == 0, 'identity failure')
                defect = missing | edges << 8
                predicted = predictions(i, j)
                require(predicted[HAND[0]] == sum(1 << int(t, 2) for t in exclude(i, j)), 'hand rule')
                for n, mask in enumerate(predicted):
                    require(mask == corroborate(i, j, n), 'predicate disagreement')
                    require(mask & ~defect == 0, 'unsound prediction')
                    if mask in (256, 512) and not missing and (n, pair in fresh) not in examples:
                        left = mask == 512
                        first, second = compatible(i, j, LITERALS[n][1], left)
                        examples[n, pair in fresh] = dict(pair=list(pair), join=[i, j], left=left,
                                                         before=sorted(first), after=sorted(second))
                counts.update(joins=1, valid=int(value == 0), missing=int(bool(missing)),
                              inactive=int(bool(edges)), both=int(bool(edges and missing)),
                              hand=int(bool(predicted[HAND[0]])), union=int(any(predicted)),
                              incorrect=int(not value and any(predicted)))
                detail.append([r, t, i, j, defect, predicted])
    require(counts['joins'] == load(HERE/'certificates.json')['joins'], 'join count')
    programs = []
    for prog, runs in sorted(frequencies.items()):
        def rejected(row):
            return any(row[-1][n] for n in prog)
        programs.append(dict(program=list(prog), runs=runs, rejected=sum(map(rejected, detail)),
                             fresh=sum(rejected(row) for row in detail if tuple(row[:2]) in fresh)))
    return dict(counts=dict(counts), digest=digest(detail), programs=programs,
                examples=[[n, flag, sample] for (n, flag), sample in sorted(examples.items())])


if __name__ == '__main__':
    dest = HERE/'results'
    result = certificate(dest)
    path = dest/'proof.json'
    if path.exists():
        require(load(path) == result, 'certificate drift')
    else:
        save(path, result)
    print(result['counts'])
    print(sorted(result['programs'], key=lambda row: -row['runs'])[:8])
    print([s for s in result['examples'] if s[0] == 23])
