"""Post-assessment finite proof. Only shorter tables enter the rejection rule."""
from collections import Counter
from functools import lru_cache
from ..routing.catalogue import joins, lemmas
from ..scaling.policy import require
from .audit import scalar
from .domain import HERE, statements
from .run import load, save


def words(n):
    return [format(j, f'0{n}b') for j in range(1 << n)]


def slide(i, text):
    p, f = lemmas()[i][:2]
    return ''.join(str(f >> int(text[j:j+p], 2) & 1) for j in range(len(text)-p+1))


@lru_cache(None)
def forbidden(i):
    p = lemmas()[i][0]
    return set(words(4)) - {slide(i, x) for x in words(p+3)}


@lru_cache(None)
def preimages(j):
    q = lemmas()[j][0]
    parents = {t: [] for t in words(3)}
    for w in words(q+2):
        parents[slide(j, w)].append(w)
    require(all(parents.values()), 'shorter table lacks triple coverage')
    return parents


def exclude(i, j):
    """Every intermediate four-letter factor must occur in the first map's image."""
    banned = forbidden(i)
    if not banned:
        return []
    return [t for t, choices in preimages(j).items()
            if all(any(w in proposal for w in banned) for proposal in choices)]


def certificate():
    result = {}
    for panel, k in (('main', 6), ('wide', 7)):
        count = Counter()
        for pair in statements(panel):
            for i, j in joins(k, *pair):
                reasons = exclude(i, j)
                # Independent enumeration of the actual composite checks soundness.
                (cost, plus, minus, missing, _), _ = scalar(k, pair, (i, j))
                require(plus+minus == 0, 'identity failed')
                require(all(missing >> int(t, 2) & 1 for t in reasons), 'false exclusion')
                count.update(joins=1, invalid=int(cost > 0), lacks_triple=int(bool(missing)),
                             rejected=int(bool(reasons)), false_rejections=int(bool(reasons) and not cost))
        result[panel] = dict(count)
    rows = []
    targets = sorted(p for p in set(statements('wide'))-set(statements('main')) if p[1] == 112)
    for pair in targets:
        for i, j in joins(7, *pair):
            parents = preimages(j)['010']
            require(forbidden(i) == {'1010'}, 'unexpected four-letter image')
            blocked = all(w.startswith('1010') for w in parents)
            report, table = scalar(7, pair, (i, j))
            require(report == ((32, 0, 0, 4, 0) if blocked else (0, 0, 0, 0, 0)), 'wrong failure')
            rows.append(dict(source=pair[0], first=i, second=j, preimages=len(parents),
                             blocked=blocked, proof=None if blocked else str(table)))
    result['to_112'] = rows
    return result


if __name__ == '__main__':
    path = HERE/'results/obstruction.json'
    data = certificate()
    if path.exists():
        require(load(path) == data, 'certificate drift')
    else:
        save(path, data)
    print(data['main'], data['wide'], len(data['to_112']), 'target joins')
