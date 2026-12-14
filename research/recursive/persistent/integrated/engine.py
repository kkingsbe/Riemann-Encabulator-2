"""One library. Each admitted program changes both later research and deployment."""
from pathlib import Path

from .calculus import BUDGET, Bill, pack, parse, operations
from .examiner import restore, check_tape
from .induction import induce
from .invent import research, optimize
from .problems import PRACTICE
from ..engine import commit, records
from ..library import digest, encode, require

CONTROLS = ('memory','wide','greedy','pairs','random')
ARMS = ('recursive',*CONTROLS,'aligned','induced')
PLANS = dict(recursive=['induced','aligned'],memory=['memory','aligned'],
             wide=['wide','aligned'],greedy=['greedy','density'])


def execute(book, word, mode, seed, omit=0):
    require(mode in ARMS,'bad arm')
    bill = Bill()
    bill.pay('load',len(encode(book))+len(word))
    meanings = restore(book,bill)
    old = parse(word,book,bill)
    check_tape(word,old,meanings,bill)
    # All arms may call earlier instructions. The flat scanners see the
    # original practice word even when the solver has a shorter description.
    scanner = mode
    require(0<=omit<=len(book),'bad mask')
    stream = word if scanner in ('memory','wide') else old
    if omit:
        stream = parse(word,book[:-omit],bill,'restricted_view')
        check_tape(word,stream,meanings,bill)
    before = operations(book,old)
    attempts = []
    for plan in PLANS.get(scanner,[scanner]):
        if plan in ('induced','memory','wide'):
            terms,log = induce(stream,book,bill,plan)
        elif plan in ('greedy','density','pairs'):
            terms,log = optimize(stream,book,bill,plan)
        else:
            terms,log = research(stream,book,bill,
                                 'memory' if scanner in ('memory','wide') else plan,seed)
        proposed = pack(book,terms,bill)
        next_book = book+proposed
        meanings = restore(next_book,bill)
        new = parse(word,next_book,bill)
        check_tape(word,new,meanings,bill)
        attempts.append(dict(plan=plan,questions=log,proposed=proposed,
                             cost=operations(next_book,new)))
    winner = min(attempts,key=lambda a:a['cost'])
    after = winner['cost']
    accepted = after<before
    candidates = winner['proposed']
    for a in attempts:
        a['reason'] = ('no improvement' if a['cost']>=before else 'admitted' if a is winner
                       else 'tie' if a['cost']==after else 'higher cost')
    receipt = dict(parent=digest(book),sample=digest(word.hex()),mode=scanner,omit=omit,
                   view=stream.hex(),attempts=attempts,candidates=candidates,
                   before=before,after=after,accepted=accepted,
                   result=digest(book+candidates if accepted else book))
    bill.pay('journal',len(encode(receipt)))
    require(bill.total()<=BUDGET,'work ceiling '+str(bill))
    return dict(**receipt,work=dict(bill))


def apply(book,event):
    require(event['parent']==digest(book),'incompatible parent')
    result = book+event['candidates'] if event['accepted'] else book
    require(event['result']==digest(result),'corrupt program')
    return result


def cycle(book,word,mode,root,index,omit=0):
    event = execute(book,word,mode,digest([root,index]),omit)
    return apply(book,event),event


def run(words,root,mode='recursive',prefix=(),start=0,stop=None,omit=0):
    journal,book = [],list(prefix)
    for i in range(start,len(words) if stop is None else stop):
        book,event = cycle(book,words[i],mode,root,i,omit if i==start else 0)
        journal.append(event)
    return journal


def checkpoints(journal, book=None):
    book = [] if book is None else book
    yield book
    for e in journal:
        book = apply(book,e)
        yield book


class Journal:
    @classmethod
    def start(cls,folder,words,root,mode='recursive'):
        require([len(w) for w in words]==list(PRACTICE),'bad practice')
        path = Path(folder)
        path.mkdir(parents=True,exist_ok=False)
        commit(path,0,None,dict(words=[w.hex() for w in words],root=root,mode=mode))
        return cls(path)

    def __init__(self,folder):
        self.folder = Path(folder)
        events = records(self.folder)
        self.head,config = next(events)
        self.words = [bytes.fromhex(w) for w in config['words']]
        self.root,self.mode = config['root'],config['mode']
        self.book,self.index = [],0
        for h,e in events:
            require(self.step(False)==e,'journal decision changed')
            self.head = h

    def step(self,persist=True):
        i = self.index
        require(i<len(self.words),'session complete')
        self.book,e = cycle(self.book,self.words[i],self.mode,self.root,i)
        self.index += 1
        if persist:
            self.head = commit(self.folder,self.index,self.head,e)
        return e
