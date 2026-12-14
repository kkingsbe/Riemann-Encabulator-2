"""Autonomous candidate generation. Only the current practice word is visible."""
from collections import Counter
from random import Random

from .calculus import ARITY, SLOTS, SPAN, definitions, parse


def ranked(stream, refs, width, offset, bill):
    n = len(stream)-width+1
    counts = Counter(stream[i:i+width] for i in range(offset,n,width))
    bill.pay('mine',len(counts)*2+max(0,(n-offset+width-1)//width)*(width+2))
    terms = []
    for w,freq in counts.most_common(SLOTS):
        if freq<2:
            break
        raw = b''.join(refs[i] for i in w)
        bill.pay('candidate',len(raw)+len(refs))
        if raw not in refs and len(raw)<=SPAN:
            terms.append((w,freq))
    return terms


def research(stream, book, bill, mode, seed):
    """A question asks whether one segmentation contains useful reusable procedures."""
    refs = definitions(book)
    trials = []
    options = []
    for width in range(2,ARITY+1):
        for offset in range(width):
            terms = ranked(stream,refs,width,offset,bill)
            if mode=='memory':
                terms = [(parse(w,book,bill,'link'),f) for w,f in terms]
            estimate = sum((len(w)-1)*(f-1) for w,f in terms)
            record = dict(width=width,offset=offset,predicted=estimate,
                          evidence=[[list(w),f] for w,f in terms])
            trials.append(record)
            options.append([w for w,_ in terms])
    priority = lambda i:trials[i]['predicted']
    eligible = list(range(len(trials)))
    if mode=='random':
        choice = Random(seed).choice(eligible)
    else:
        choice = max(eligible,key=priority)
    for i,row in enumerate(trials):
        row['reason'] = ('selected' if i==choice else 'agenda' if i not in eligible else
                         'sample' if mode=='random' else 'no repeat' if not row['evidence'] else
                         'lower return' if priority(i)<priority(choice) else 'tie')
    return options[choice],trials


def optimize(stream, book, bill, mode):
    """Forward greedy dictionary optimization. Refit after each accepted coordinate."""
    refs = definitions(book)
    chosen, trials = [], []
    upper = 2 if mode=='pairs' else ARITY
    for _ in range(SLOTS):
        counts = Counter()
        for l in range(2,upper+1):
            n = max(0,len(stream)+1-l)
            counts.update(stream[i:i+l] for i in range(n))
            bill.pay('mine',(l+2)*n)
        bill.pay('mine',2*len(counts))
        options = []
        for term,f in counts.items():
            if f<2:
                continue
            size = len(term)
            raw = b''.join(refs[x] for x in term)
            bill.pay('candidate',len(raw)+len(refs))
            if raw not in refs and len(raw)<=SPAN:
                options.append(((size-1)*(f-1),term,raw))
        if not options:
            break
        if mode=='density':
            _,term,raw = max(options,key=lambda p:(p[0]*60//len(p[1]),p[1]))
        else:
            _,term,raw = max(options)
        next_word = stream.replace(term,bytes([len(refs)]))
        bill.pay('substitute',len(stream))
        trials.append(dict(choices=len(options),winner=list(term),
                           return_now=len(stream)-len(next_word)-len(term)+1,
                           reason='best '+mode+' priority, lexical tie break'))
        stream = next_word
        refs.append(raw)
        chosen.append(term)
    return chosen,trials
