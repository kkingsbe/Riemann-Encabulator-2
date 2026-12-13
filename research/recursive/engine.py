"""Bounded search interpreter. Programs are eight integers, never arbitrary code."""
from math import gcd
from random import Random
from problems import check

WIDTH = 8
INITIAL = (0,1,2,3,4,5,6,7)
GREEDY = (1,)*WIDTH


def validate(program):
    if not (type(program)==tuple and len(program)==WIDTH and
            all(type(x)==int and 0<=x<WIDTH for x in program)):
        raise ValueError("invalid program")
    return program


def reduce_rows(rows, index):
    # Exact fraction-free quotient by the selected row.
    v=rows[index]
    if not v:
        return rows
    j=next(i for i,a in enumerate(v) if a)
    answer=[]
    for w in rows:
        if not w or not w[j]:
            answer.append(w)
            continue
        u=tuple(a*v[j]-b*w[j] for a,b in zip(w,v))
        d=gcd(*u)
        answer.append(tuple(a//d for a in u) if d else ())
    return tuple(answer)


class Solver:
    """Memoized transitions are local to one immutable task. No history as input."""
    def __init__(self,task):
        self.task=task
        matrices=tuple(tuple(v if any(v) else () for v in m) for m in task.matrices)
        self.states={0:(matrices,task.goal)}
        self.actions={}
        self.panels={}
        self.calls=0

    def priorities(self,mask):
        matrices,deficits=self.states[mask]
        available=[sum(map(bool,m)) for m in matrices]
        # Modes differ by scarcity, price and incomplete rank. Scores are integer.
        rare=[65536//max(n,1) for n in available]
        choices=[]
        for i,cost in enumerate(self.task.cost):
            live=[j for j,m in enumerate(matrices) if m[i]]
            if not live:
                continue
            gain=len(live)
            scarcity=sum(rare[j] for j in live)
            need=sum(deficits[j] for j in live)
            finish=sum(deficits[j]==1 for j in live)
            scores=(gain,65536*gain//cost,scarcity,scarcity//cost,
                    65536*need//cost,65536*gain*gain//cost,
                    65536*(gain+3*finish)//cost,65536*gain//(cost*cost))
            choices.append((scores,gain,-cost,-i))
        if not choices:
            raise ValueError('goal not achievable')
        self.actions[mask]=tuple(-max((s[op],g,c,i) for s,g,c,i in choices)[-1]
                                 for op in range(WIDTH))

    def run(self,policy):
        validate(policy)
        self.calls+=1
        mask=0
        while any(self.states[mask][1]):
            if mask not in self.actions:
                self.priorities(mask)
            i=self.actions[mask][policy[mask.bit_count()%WIDTH]]
            nxt=mask|(1<<i)
            if nxt not in self.states:
                matrices,deficits=self.states[mask]
                new=tuple(reduce_rows(m,i) for m in matrices)
                goals=tuple(d-int(bool(m[i])) for d,m in zip(deficits,matrices))
                self.states[nxt]=(new,goals)
            mask=nxt
        if mask not in self.panels:
            picks=tuple(i for i in range(len(self.task.cost)) if mask>>i&1)
            self.panels[mask]=(check(self.task,picks),picks)
        return self.panels[mask]


def random_program(rng):
    return tuple(rng.randrange(WIDTH) for _ in range(WIDTH))


def propose(editor, target, step, seed):
    """One instruction mutates a solver or another editor using identical semantics."""
    op=validate(editor)[step%WIDTH]
    x=list(validate(target))
    rng=Random(seed)
    i,j=sorted(rng.sample(range(WIDTH),2))
    k=rng.randrange(WIDTH)
    a=rng.randrange(WIDTH)
    if op==0:              # one literal
        x[k]=a
    elif op==1:            # paired transposition
        x[i],x[j]=x[j],x[i]
    elif op==2:            # reuse an existing instruction
        x[i:j+1]=[x[k]]*(j+1-i)
    elif op==3:            # whole program
        x=list(random_program(rng))
    elif op==4:            # uniform specialization
        x=[a]*WIDTH
    elif op==5:            # new prefix
        x[:k+1]=[a]*(k+1)
    elif op==6:            # new suffix
        x[k:]=[a]*(WIDTH-k)
    elif op==7:            # fresh block
        x[i:j+1]=random_program(rng)[:j+1-i]
    if tuple(x)==target:
        x[k]=(x[k]+rng.randrange(1,WIDTH))%WIDTH
    return validate(tuple(x))


def edit(editor, target, objective, seeds, trace=None):
    # Identical call count, even on duplicates. Strict improvement only.
    current=target
    best=objective(current)
    for step,seed in enumerate(seeds):
        proposal=propose(editor,current,step,seed)
        value=objective(proposal)
        if trace is not None:
            trace.append([editor[step%WIDTH],proposal,value,value<best])
        if value<best:
            current,best=proposal,value
    return current
