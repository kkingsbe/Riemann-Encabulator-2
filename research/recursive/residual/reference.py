"""Independent word sets, path costs and weighted rule induction."""
from functools import lru_cache

from ..economy.reference import left_words, right_words, restricted, proof
from ..scaling.policy import digest, key, require
from ..selection.reference import verification
from .development import split
from .ledger import feed

GROUPS = ((8,9),(0,7),(2,5),(1,3,4,6))
COMPACT = (8207,9231,10271)


def fallback(mask):
    if mask & 256:
        return 16640
    if mask & 512:
        return 16896
    return 16384+mask if mask else 0


def screen(args, mask, wide=False):
    size = (1<<args[2])-1
    ops = (8192+size,9216+size,10367) if wide else COMPACT
    for op in ops:
        defect = proof(*args[:4],op)
        if defect:
            require(mask & defect, 'false fixed rejection')
            return op
    return fallback(mask)


@lru_cache(None)
def endpoint_support(p,f,q,e):
    mask = 15 if e==8 else 15<<(q-4)
    return {x & mask for x in left_words(p,f,q,e)}


def candidates(args, e):
    p,f,q,g = args[:4]
    need = right_words(q,g)[e]
    if e<8:
        return sorted(need.intersection(restricted(p,f,q,31)))
    projection = 15 if e==8 else 15<<(q-4)
    flip = 1 if e==8 else 1<<(q-1)
    allowed = endpoint_support(p,f,q,e)
    return sorted(w for w in need if not w & flip and w & projection in allowed)


@lru_cache(250000)
def path_cost(p,f,q,e,w):
    # Follow all p-bit edges with ordinary Python sets, low window first.
    length = q if e>=8 else q+2
    cost = 0
    possible = set(range(1<<(p-1)))
    for j in range(length):
        cost += 2
        flip = 1 if j==0 and e==8 else 1<<(p-1) if j==length-1 and e==9 else 0
        if flip:
            cost += 3
        edges = {x | high for x in possible for high in (0,1<<(p-1))}
        possible = {x//2 for x in edges if f>>x&1 == w>>j&1
                    and (not flip or (f>>x ^ f>>(x^flip)) & 1)}
        if not possible:
            break
        if j+1<length:
            cost += 6
    require(bool(possible)==(w in left_words(p,f,q,e)), 'intermediate word')
    return cost


@lru_cache(300000)
def event_receipt(args,e):
    p,f,q,g = args[:4]
    words = candidates(args,e)
    require(words, 'not a compact survivor')
    allowed = left_words(p,f,q,e)
    dead = allowed.isdisjoint(right_words(q,g)[e])
    guard = 3+(4 if e>=8 else 3*((4<<q)//64))
    cost = guard
    for w in words:
        cost += 2+path_cost(p,f,q,e,w)
        if w in allowed:
            break
    require(dead==all(w not in allowed for w in words), 'bad reduction')
    return (len(words),guard,cost,int(dead))


def predict(events,group,limit):
    charge = 1
    for e in GROUPS[group]:
        n,guard,cost,rejected = events[e]
        charge += guard if n>limit else cost
        if n<=limit and rejected:
            return e,charge
    return None,charge


def infer(examples):
    options = {(j,events[e][0]) for _,_,events in examples
               for j,group in enumerate(GROUPS) for e in group if events[e][-1]}
    result = []
    while options:
        scored = []
        for j,k in options:
            gain = 0
            for weight,direct,events in examples:
                event,charge = predict(events,j,k)
                gain += weight*((direct if event is not None else 0)-charge)
            scored.append((-gain,j,k))
        loss,j,k = min(scored)
        if loss>=0:
            break
        result.extend((j,k,-loss))
        options = {(f,n) for f,n in options if f!=j}
        examples = [x for x in examples if predict(x[2],j,k)[0] is None]
    return [len(result)//3]+result+[0]*(12-len(result))


def check_training(rec, master, defects):
    i = rec['i']
    dev,held = split(key(master,i,'families'))
    require((dev,held,i+64)==(rec['dev'],rec['held'],rec['history'])
            and len(set(dev+held))==25, 'development overlap')
    inputs, labels = feed(i+64,dev)
    good = [j for j,v in enumerate(labels) if v==0]
    bad = [j for j,v in enumerate(labels) if v<0]
    selected = sorted(good[:1]+bad[:3])
    fit = rec['fit']
    require(fit['indices']==selected, 'history selection')
    examples = []
    for j,log in zip(selected,fit['evidence'],strict=True):
        args = inputs[j]
        defect = defects[args]
        code = screen(args,defect)
        require(code==log[0]==(16384-labels[j] if labels[j] else 0),'bad training visit')
        direct = verification(args,defect)
        # At most one hit is replayed into a cold source-update cache.
        if not defect:
            direct += 11*(4<<10)
        events = [event_receipt(args,e) for e in range(10)]
        # The locked fit meter closes after four history-weight operations.
        # These belong to training, not deployment. Also check a direct-only fit.
        require(log[1:]==[direct+4]+[v for d in events for v in d],'training costs')
        w = len(bad) if defect else len(good)*max(1,min(3,len(bad)))
        examples.append((w,direct,events))
    model = fit['model']
    recorded = infer([(w,d+4,events) for w,d,events in examples])
    require(recorded==model[1:14] and model[14]>=model[0]>0, 'induction')
    clean = infer(examples)
    require(clean[0]==recorded[0] and clean[1::3]==recorded[1::3] and
            clean[2::3]==recorded[2::3], 'four-unit adjustment changed a choice')
    require(digest(fit)==rec['restored'], 'restoration')
    return tuple((model[2+3*s],model[3+3*s]) for s in range(model[1]))
