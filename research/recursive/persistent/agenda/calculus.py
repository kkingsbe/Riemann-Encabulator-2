"""Small proof kernel for translation-invariant implications on the integer lattice."""
from ..library import require

ZERO = (0, 0)
WIDTH = 5


def pattern(points):
    return tuple(sorted(set(points)))


def translate(x, d):
    return x[0]+d[0], x[1]+d[1]


def validate(rule):
    require(1 <= len(rule) <= WIDTH and rule == pattern(rule) and ZERO not in rule,
            'invalid hypotheses')
    require(all(len(pt) == 2 and all(type(i) is int for i in pt) for pt in rule), 'bad site')


def verify(book, rule, steps):
    """Use only ground instances of earlier theorems, translated to the cited sites."""
    validate(rule)
    facts = set(rule)
    require(2 <= len(steps) <= WIDTH+1, 'proof length')
    for line in steps:
        require(len(line) == 3 and all(type(x) is int for x in line), 'invalid proof instruction')
        key, i, j = line
        require(0 <= key < len(book), 'forward reference')
        require((i, j) not in facts, 'duplicate conclusion')
        for dx, dy in book[key]:
            require((i+dx, j+dy) in facts, 'unproved condition')
        facts.add((i, j))
    require(steps[-1][1:] == [0, 0], 'missing conclusion')
    require(not any(set(t) <= set(rule) for t in book), 'dominated publication')


def unpack(points):
    result = tuple(tuple(x) for x in points)
    validate(result)
    return result


def restore(axioms, papers):
    book = [unpack(r) for r in axioms]
    for paper in papers:
        require(set(paper) == {'if', 'proof'}, 'unexpected paper field')
        rule = unpack(paper['if'])
        verify(book, rule, paper['proof'])
        book.append(rule)
    return book
