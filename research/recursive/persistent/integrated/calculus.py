"""Immutable rule format, symbol accounting and optimal tokenization."""
from collections import Counter

from .problems import ALPHABET
from ..library import digest, require

SLOTS = 6
ARITY = 5
SPAN = 512
BUDGET = 2_000_000
BASE = [bytes([x]) for x in range(ALPHABET)]


class Bill(Counter):
    def pay(self, name, units):
        require(type(units) is int and units >= 0, 'bad charge')
        self[name] += units


def definitions(book):
    return BASE+[bytes.fromhex(r['word']) for r in book]


def pack(book, phrases, bill):
    """The only instruction is an ordered product of previously certified programs."""
    result = []
    refs = definitions(book)
    require(len(phrases)<=SLOTS,'publication quota')
    for term in phrases:
        require(2<=len(term)<=ARITY and max(term)<len(refs), 'illegal composition')
        word = b''.join(refs[x] for x in term)
        require(len(word)<=SPAN and word not in refs,'duplicate or oversized instruction')
        record = dict(term=list(term),word=word.hex())
        record['id'] = digest(record)
        bill.pay('publish',len(word)*2+len(term)+32)
        refs.append(word)
        result.append(record)
    return result


def parse(word, book, bill, label='parse'):
    """Shortest segmentation into earlier words. Prefer later instructions on ties."""
    if not book:
        bill.pay(label,len(word))
        return word
    n = len(word)
    choices = [[] for _ in BASE]
    setup = 0
    for t,r in reversed(list(enumerate(book,ALPHABET))):
        s = bytes.fromhex(r['word'])
        choices[s[0]].append((s,len(s),t,1+(len(s)+7)//8))
        setup += len(s)+1
    dist = [n+1]*n+[0]
    token = bytearray(n)
    widths = [len(s) for s in definitions(book)]
    probes = 0
    for i in range(n-1,-1,-1):
        x = word[i]
        best = dist[i+1]
        pick = x
        for s,l,t,fee in choices[x]:
            probes += 1
            if i+l<=n and dist[i+l]<best:
                probes += fee
                if word.startswith(s,i):
                    best,pick = dist[i+l],t
        token[i] = pick
        dist[i] = best+1
    out = bytearray()
    i = 0
    while i<n:
        x = token[i]
        out.append(x)
        i += widths[x]
    bill.pay(label,setup+probes+4*n+len(out))
    return bytes(out)


def operations(book, code):
    return sum(len(r['term'])-1 for r in book)+len(code)-1
