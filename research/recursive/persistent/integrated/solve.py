"""Cold solver. Always re-evaluate every rule, including unused instructions."""
import numpy as np

from .calculus import Bill, operations, parse
from .examiner import evaluate
from .problems import MOD, INF, DIM
from ..library import require, digest, encode

SOLVE_CAP = 3_000_000


def compute(q,book,tape):
    values = [np.asarray(a,dtype=np.int64) for a in q['operators']]
    if q['family']=='linear':
        def multiply(a,b):
            return (a@b)%MOD
    else:
        def multiply(a,b):
            return np.minimum((a[:,:,None]+b[None,:,:]).min(axis=1),INF)
    for seq in [r['term'] for r in book]+[tape]:
        z = values[seq[0]]
        for t in seq[1:]:
            z = multiply(z,values[t])
        values.append(z)
    return values[-1].tolist()


def prove(q,book):
    bill = Bill()
    word = bytes.fromhex(q['word'])
    bill.pay('input',len(encode(book))+len(word)+6*DIM**2)
    code = parse(word,book,bill)
    count = operations(book,code)
    answer = compute(q,book,code)
    bill.pay('multiply',count*2*DIM**3)
    expected,quantity = evaluate(q,book,code,bill)
    require(expected==answer and count==quantity,'different evaluations')
    bill.pay('output',2*len(code)+2*DIM**2)
    require(bill.total()<=SOLVE_CAP,'deployment cap')
    return dict(program=digest(book),tape=code.hex(),answer=answer,
                products=count,total=bill.total(),parts=dict(bill))


def check(q,book,receipt):
    require(receipt['program']==digest(book),'wrong program')
    answer,count = evaluate(q,book,bytes.fromhex(receipt['tape']),Bill())
    require(answer==receipt['answer'] and count==receipt['products'],'bad result')
    require(prove(q,book)==receipt,'changed costs or deployment')
