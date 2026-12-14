"""One paired experiment. Search receives unlabeled words. Only review sees operators."""
from time import process_time
from random import Random

from .calculus import Bill, pack
from .engine import ARMS, CONTROLS, checkpoints, run
from .problems import FAMILIES, LENGTHS, source, practice, exam, crossing
from .solve import prove
from ..library import digest, require

FORKS = ('remove','mute','greedy','wide')
# The no-training solver receives only the generators and the request.
RIVALS = (*CONTROLS,'literal')


def train(job):
    started = process_time()
    root, family = job
    law = source(root,family)
    words = practice(law,root)
    streams = {arm:run(words,root,arm,stop=6 if arm=='recursive' else 3) for arm in ARMS}
    history = streams['recursive']
    states = list(checkpoints(history))
    interventions = {}
    for i in (1,2):
        parent,prior = states[i],states[i-1]
        size = len(parent)-len(prior)
        # Start immediately before B or C. Excluded descendants are unavailable.
        # A removed program can be reinvented in any open publication slot.
        cut = run(words,root,prefix=prior,start=i)
        restrained = run(words,root,prefix=parent,start=i,stop=3,omit=size)
        greedy = run(words,root,'greedy',prefix=parent,start=i,stop=3)
        wide = run(words,root,'wide',prefix=parent,start=i,stop=3)
        restored = run(words,root,prefix=parent,start=i)
        require(restored==history[i:],'restoration mismatch')
        interventions[str(i)] = dict(remove=cut,mute=restrained,greedy=greedy,wide=wide,
                                     lost=size,restored=digest(restored))
    doc = dict(root=root,family=family,words=[w.hex() for w in words],
               branches=streams,forks=interventions)
    return doc, process_time()-started


def export(doc):
    """Only definitions and dependencies travel. Discard practice and all search state."""
    paths = {a:list(checkpoints(stream)) for a,stream in doc['branches'].items()}
    copies = {}
    for i in (1,2):
        for name in FORKS:
            base = paths['recursive'][i-int(name=='remove')]
            copies[name+str(i)] = list(checkpoints(doc['forks'][str(i)][name],base))
    return dict(root=doc['root'],family=doc['family'],paths=paths,interventions=copies)


def informed(law):
    """Diagnostic with the hidden generator supplied to the solver free of charge."""
    book = []
    for depth,layer in enumerate(law):
        terms = [bytes(6*depth+x for x in word) for word in layer]
        book.extend(pack(book,terms,Bill()))
    return book


def examine(job):
    """Fresh solver on every query. Never provide saved operator values or answers."""
    started = process_time()
    methods, key = job
    root,family = methods['root'],methods['family']
    paths = methods['paths']
    law = source(root,family)
    token = digest([key,root])
    tasks = [exam(law,family,token,i) for i in range(3)]
    tasks.append(crossing(law,family,token))
    unrelated = dict(tasks[2])
    rng = Random(digest([token,'unstructured']))
    unrelated['word'] = bytes(rng.choices(range(6),k=LENGTHS[2])).hex()
    tasks.append(unrelated)
    require(len({q['word'] for q in tasks})==len(tasks),'repeated test')

    # Content deduplication is an offline evaluation convenience only. Every arm
    # pays the complete cold bill, also when the same method was rediscovered.
    measurements, uses = {}, {}
    def test(label, level, book):
        address = str(level)+'-'+digest(book)
        if address not in measurements:
            measurements[address] = prove(tasks[level],book)
        uses[label] = address

    for i in range(len(tasks)):
        test('literal/'+str(i),i,[])
    for arm,path in paths.items():
        for t,book in enumerate(path[1:],1):
            test(arm+str(t),2,book)
        if arm in ('recursive',*CONTROLS):
            for i in (0,1,3):
                test(arm+'/'+str(i),i,path[3])
    for name,path in methods['interventions'].items():
        test('fork/'+name,2,path[1])
        test('end/'+name,2,path[3-int(name[-1])])
    test('recursive/4',4,paths['recursive'][3])
    test('supplied',2,informed(law))
    for label,addr in uses.items():
        require(measurements[addr]['answer']==measurements[uses['literal/'+addr[0]]]['answer'],
                'mismatched answer '+label)
    result = dict(root=root,family=family,questions=tasks,receipts=measurements,uses=uses)
    return result, process_time()-started
