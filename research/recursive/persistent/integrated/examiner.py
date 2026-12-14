"""Read inert certificates. No dependence on the discovery engine or its parser."""
from .problems import ALPHABET, MOD, INF, DIM, FAMILIES
from .calculus import ARITY, SPAN, SLOTS
from ..library import digest, require


def restore(book,bill):
    """An equality in the free monoid is valid under every associative interpretation."""
    require(type(book) is list and len(book)<=SLOTS*6,'program size')
    meanings = [(x,) for x in range(ALPHABET)]
    for r in book:
        require(set(r)=={'word','term','id'} and type(r['term']) is list
                and 2<=len(r['term'])<=ARITY,'bad definition')
        letters = []
        for i in r['term']:
            require(type(i) is int and 0<=i<len(meanings),'forward reference')
            letters.extend(meanings[i])
        require(len(letters)<=SPAN and tuple(letters) not in meanings and
                bytes(letters).hex()==r['word'],'false equality')
        require(digest(dict(term=r['term'],word=r['word']))==r['id'],'bad proof name')
        meanings.append(tuple(letters))
        bill.pay('certify',len(letters)*3+len(r['term'])+len(meanings)+32)
    return meanings


def check_tape(word, code, meanings, bill):
    ptr = 0
    for i in code:
        require(i<len(meanings),'unproved operation')
        for x in meanings[i]:
            require(ptr<len(word) and word[ptr]==x,'invalid application')
            ptr+=1
    require(ptr==len(word),'incomplete proof')
    bill.pay('proof',len(code)+2*len(word))


def product(x, y, route):
    out = [[INF if route else 0 for _ in range(DIM)] for _ in range(DIM)]
    for i,row in enumerate(x):
        z = out[i]
        for k,v in enumerate(row):
            if route:
                for j,w in enumerate(y[k]):
                    if v+w<z[j]:
                        z[j] = v+w
            else:
                for j,w in enumerate(y[k]):
                    z[j] = (z[j]+v*w)%MOD
    return out


def evaluate(question,book,code,bill):
    """Check via a second evaluator, associating from the right at every node."""
    meanings = restore(book,bill)
    check_tape(bytes.fromhex(question['word']),code,meanings,bill)
    route = question['family']=='routes'
    values = list(question['operators'])
    require(question['family'] in FAMILIES and len(values)==ALPHABET and
            all(len(m)==DIM and all(len(row)==DIM and
                all(type(x) is int and 0<=x<(INF+1 if route else MOD) for x in row)
                for row in m) for m in values),'invalid instance')
    cost = 0
    for seq in [r['term'] for r in book]+[code]:
        a = values[seq[-1]]
        for i in reversed(seq[:-1]):
            a = product(values[i],a,route)
            cost += 1
        values.append(a)
    bill.pay('recompute',cost*2*DIM**3)
    return values[-1],cost
