"""Small independent expander. No code from the miner, proposer or VM."""
from ..library import digest, require


def inline(tokens, archive, shift=0):
    result = []
    for t in tokens:
        if type(t) is int:
            require(0 <= t <= 255, 'invalid leaf')
            guard, pair = divmod(t, 32)
            port, op = divmod(pair, 8)
            if op >= 2:
                port = (port+shift) % 4
            result.append(32*guard+8*port+op)
        else:
            k, argument = t
            require(k in archive and digest(archive[k]) == k and type(argument) is int
                    and 0 <= argument < 4, 'bad premise')
            result.extend(inline(archive[k]['tokens'], archive, (argument+shift) % 4))
        require(len(result) <= 16, 'too many instructions')
    return result


def certify(body, archive, images):
    for i in range(4):
        reference = inline(body['tokens'], archive, i)
        require(images[i] == reference, 'false substitution law')
    require(digest(images[0]) == digest(body['expansion']), 'invalid expansion proof')


def check_occurrences(proposal, programs, hits, archive):
    """At least two different successful programs contain a specialization."""
    distinct = set()
    for i, start, binding in proposal['occurrences']:
        require(type(i) is int and 0 <= i < len(programs) and type(binding) is int
                and 0 <= binding < 4 and type(start) is int and start >= 0, 'bad citation')
        word = inline(proposal['body']['tokens'], archive, binding)
        require(programs[i][start:start+len(word)] == word and hits[i]['hits'], 'bad example')
        distinct.add(tuple(programs[i]))
    require(len(distinct) >= 2, 'insufficient recurrence')
