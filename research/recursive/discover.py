"""Heuristic search for eight common rings. The integer checker makes the decision."""
import random
import numpy as np
import json
from panel import HERE, certify


def pool(n, size, rng):
    bits = set()
    while len(bits)<size:
        k = 0
        v = []
        jumps = set(rng.sample(range(n),n//2))
        for i in range(n):
            k ^= i in jumps
            v.append(k)
        bits.add(tuple(v if rng.randrange(2) else (1-b for b in v)))
    return np.array(sorted(bits),dtype=np.int32)


def features(x):
    a,b,c,d = (np.roll(x,j,axis=-1) for j in range(4))
    return np.stack([t.sum(-1) for t in [a,a*b,a*c,a*b*c,a*d,a*b*d,a*c*d,a*b*c*d]],-1)


def search(n,size,rounds,seed):
    rng = random.Random(seed)
    table=json.loads((HERE/'../accumulation/ca/classes.json').read_text())
    ref=np.array([p['full'] for p in table if p['r']==4])
    x=pool(n,size,rng)
    keys=np.roll(x,1,1)*4+2*x+np.roll(x,-1,1)
    base=features(x)
    data=np.stack([features((k>>keys)&1)-base for k in range(256)]).astype(float)
    high=data[ref==8]
    best=256
    for trial in range(rounds):
        ids = rng.sample(range(size),8)
        for j in range(18):
            # Candidate rows normal to the current seven-row span can add rank.
            # Use a floating heuristic only here. Exact checking is compulsory.
            replace = j%8
            sub=high[:,ids[:replace]+ids[replace+1:]]
            _,s,v=np.linalg.svd(sub,full_matrices=True)
            gain=(np.abs(np.einsum('ij,ikj->ik',v[:,-1],high))>1e-7)
            score=gain[s[:,-1]>1e-7].sum(0)
            score[ids]=-1
            ids[replace]=int(rng.choice(np.flatnonzero(score==score.max())))
            gap=int(sum(ref-np.linalg.matrix_rank(data[:,ids])))
            if gap<best:
                best=gap
                print(f'length {n}, restart {trial}, step {j}, missing ranks {gap}',flush=True)
            if gap==0:
                words=[''.join(map(str,b)) for b in x[ids]]
                print(certify(words))
                return words
    raise ValueError("No complete panel in this search budget")


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--length',type=int,default=16,choices=(16,20,24,28,32))
    p.add_argument('--rounds',type=int,default=700)
    a=p.parse_args()
    print(json.dumps(search(a.length,600,a.rounds,8741),indent=2))
