"""Separate integer implementation of the interpreter, search state and objective."""
from functools import lru_cache
from itertools import product

MASK=(1<<64)-1


def mix(x):
    x &= MASK
    x=(x^(x>>30))*0xbf58476d1ce4e5b9 & MASK
    x=(x^(x>>27))*0x94d049bb133111eb & MASK
    return x^(x>>31)


def draws(seed):
    while True:
        seed=(seed+0x9e3779b97f4a7c15)&MASK
        yield mix(seed)


def instruction(program,pool,bits,age,t,limit,rng):
    coin,r,q,mask=[next(rng) for _ in range(4)]
    x=pool[0]
    bound=(1<<bits)-1
    for j,byte in enumerate(program.to_bytes(8,'little')):
        r=mix(r+j)
        q=mix(q+j)
        guard,kind=divmod(byte,32)
        source,op=divmod(kind,8)
        draw=coin>>(8*j)&255
        if not (True,draw<128,draw<64,draw<32,age>=8,age<4,2*t>=limit,False)[guard]:
            continue
        y=(pool[0],pool[1+(q>>32)%3],pool[(q>>32)%4],q&bound)[source]
        if op==0: x^=1<<(r%bits)
        if op==1: x^=r & mask & mix(r)
        if op==2: x=y
        if op==3: x=y^((x^y)&r)
        if op==4: x &= y
        if op==5: x |= y
        if op==6: x ^= y
        if op==7:
            low=r%bits
            x=(x%(1<<low))|((y>>low)<<low)
        x &= bound
    return x


def edits(p,pool,seed,count,age=0):
    rng=draws(seed)
    return [instruction(p,pool,64,age+t,t,count,rng) for t in range(count)]


@lru_cache(maxsize=1000)
def cases(k,r):
    data=[]
    for symbols in product('01',repeat=k+2):
        x=''.join(symbols)
        y=''.join(str(r>>int(x[j:j+3],2)&1) for j in range(k))
        data.append((*[int(x[j:j+k],2) for j in range(3)],int(y,2)))
    return data


@lru_cache(maxsize=50000)
def loss(k,r,s,genome):
    f=[0]+[(genome>>i)&1 for i in range((1<<k)-1)]
    seen=set()
    residual=0
    for a,b,c,y in cases(k,r):
        t=f[a]*4+f[b]*2+f[c]
        seen.add(t)
        residual+=int(f[y]!=(s>>t)&1)
    missing=8-len(seen)
    for d in (1,1<<(k-1)):
        missing+=all(f[j]==f[j^d] for j in range(1<<k))
    return residual+missing*(1<<(k-2))


def solve(program,row,graphs=()):
    k,r,s,seed,n=row
    bits=(1<<k)-1 if k else 15
    rng=draws(seed)
    elite={}
    def add(word):
        if k:
            value=loss(k,r,s,word)
        else:
            edges,opt=graphs[r]
            x=word*2
            value=opt-sum(w for i,j,w in edges if (x>>i&1)!=(x>>j&1))
        elite[word]=value
        if len(elite)>4:
            loser=sorted(elite,key=elite.get)[-1]
            del elite[loser]
    for _ in range(4):
        add(next(rng)%(1<<bits))
    first=0 if min(elite.values()) else 4
    age=0
    for t in range(n-4):
        ranked=sorted(elite,key=elite.get)
        best=elite[ranked[0]]
        pool=ranked+[ranked[0]]*(4-len(ranked))
        add(instruction(program,pool,bits,age,t,n-4,rng))
        score=min(elite.values())
        age=age+1 if score>=best else 0
        if not score and not first:
            first=t+5
    winner=min(elite,key=elite.get)
    return [elite[winner],winner,first]
