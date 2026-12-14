"""Infer a set of product instructions that explains a long stretch of practice."""
from collections import Counter

from .calculus import ARITY, SLOTS, SPAN, definitions, parse

ORIGINS = 13
TRIES = 96


def induce(stream, book, bill, mode):
    """Backtrack over recurrent phrases. A hypothesis predicts the next instruction
    given just its first symbol. It fails at the first contradictory occurrence.
    """
    refs = definitions(book)
    known = set(refs)
    raw = mode in ('memory','wide')
    # The wide control may join any 2..5 earlier instructions on the original tape.
    wide = mode=='wide' and bool(book)
    freq, memo = {}, {}
    if not wide:
        for k in range(2,ARITY+1):
            n = max(0,len(stream)+1-k)
            freq[k] = Counter(stream[i:i+k] for i in range(n))
            bill.pay('mine',n*(k+2)+len(freq[k])*2)
    else:
        index = [[] for _ in range(6)]
        buckets = {}
        for length in (2,3,4,5,6):
            buckets[length] = {}
            for i in range(len(stream)-length+1):
                buckets[length].setdefault(stream[i:i+length],[]).append(i)
            bill.pay('index',len(stream)*(length+2))
        for i,w in enumerate(refs):
            index[w[0]].append((i,w))
    counts = {}
    costs = Counter()

    def alternatives(pos):
        if pos in memo:
            return memo[pos]
        # Each entry links the observed phrase to an executable expression.
        if wide:
            paths = {pos:b''}
            possible = {}
            for depth in range(1,ARITY+1):
                step = {}
                for j,prefix in paths.items():
                    if j>=len(stream):
                        continue
                    for i,w in index[stream[j]]:
                        costs['link'] += 2+(len(w)+7)//8
                        end = j+len(w)
                        if end-pos<=SPAN and stream.startswith(w,j):
                            step[end] = prefix+bytes([i])
                if depth>=2:
                    for end,v in step.items():
                        possible.setdefault(stream[pos:end],v)
                paths = step
        else:
            possible = {stream[pos:pos+l]:stream[pos:pos+l]
                        for l in range(2,min(ARITY,len(stream)-pos)+1)}
        options = []
        for token,term in possible.items():
            word = token if raw else b''.join(refs[x] for x in term)
            costs['candidate'] += 2+len(word)
            if word in known or len(word)>SPAN:
                continue
            if wide:
                if word not in counts:
                    # Count non-overlapping matches using an index on the raw tape.
                    starts = buckets[min(6,len(word))][word[:6]]
                    last = total = 0
                    for j in starts:
                        if j>=last and stream.startswith(word,j):
                            total += 1
                            last = j+len(word)
                    counts[word] = total
                    costs['mine'] += len(starts)*(2+(len(word)+7)//8)
                f = counts[word]
            else:
                f = freq[len(token)][token]
            if f<2:
                continue
            if mode=='memory':
                term = parse(token,book,bill,'link')
            # An unparsed observer estimates value in original operations.
            options.append(((len(token)-1)*(f-1),token,term))
        memo[pos] = sorted(options,reverse=True)
        return memo[pos]

    log = []
    champion = None
    for start in range(min(ORIGINS,len(stream))):
        attempts = 0
        best = (0,[])
        def search(pos, rules):
            nonlocal attempts,best
            attempts += 1
            while pos<len(stream):
                pair = rules.get(stream[pos])
                costs['hypothesis'] += 2
                if pair is None:
                    break
                token,_ = pair
                costs['hypothesis'] += 1+(len(token)+7)//8
                if not stream.startswith(token,pos):
                    break
                pos += len(token)
            if pos-start>best[0]:
                best = pos-start,[term for token,term in rules.values()]
            if pos==len(stream) or len(rules)==SLOTS or stream[pos] in rules:
                return
            for _,token,term in alternatives(pos):
                if attempts>=TRIES:
                    break
                rules[token[0]] = (token,term)
                search(pos+len(token),rules)
                del rules[token[0]]

        search(start,{})
        log.append(dict(start=start,trials=attempts,reach=best[0],terms=[list(t) for t in best[1]]))
        if champion is None or best[0]>champion[0]:
            champion = best[0],start,best[1]
        if best[0]>=len(stream)-start-6 and best[0]*5>4*len(stream):
            break
    for q in log:
        q['reason'] = ('selected' if q['start']==champion[1] else
                       'shorter explanation' if q['reach']<champion[0] else 'tie')
    for label,n in costs.items():
        bill.pay(label,n)
    return champion[2],log
