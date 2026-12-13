"""Exact finite check for a common recoding of three pairs of automata."""
from itertools import product
import json

from truth import verify, valid

PAIRS = ((42,34), (76,4), (247,209))
FOUND = 0x888888888888c8888888c8888888c888


def clauses(width):
    # For each (k+2)-block and guessed triple of encoded inputs, forbid
    # exactly the assignment that sets the encoded output to the wrong bit.
    # A clause is two masks indicating variables that may not simultaneously
    # assume the prescribed values (ones, zeroes).
    raw = set()
    for r,s in PAIRS:
        for bits in product('01',repeat=width+2):
            x = ''.join(bits)
            y = ''.join(str(r >> int(x[j:j+3],2) & 1) for j in range(width))
            indices = [int(x[j:j+width],2) for j in range(3)] + [int(y,2)]
            for t in range(8):
                values = [t>>2, t>>1&1, t&1, 1-(s>>t&1)]
                masks = [0,0]
                for i,v in zip(indices,values,strict=True):
                    masks[v] |= 1 << i
                if not masks[0] & masks[1]:
                    raw.add((masks[1],masks[0]))
    return sorted(raw)


def enumerate_tables(width):
    """Branch on a free variable after forced assignments. No symmetry pruning."""
    limit = (1 << (1<<width)) - 1
    def visit(on,off,remaining):
        while True:
            pending = []
            changed = False
            for a,b in remaining:
                if a & off or b & on:
                    continue  # already different from the forbidden pattern
                free = (a|b) & ~(on|off)
                if not free:
                    return  # contradiction
                if free & (free-1) == 0:
                    on |= free & b
                    off |= free & a
                    changed = True
                else:
                    pending.append((a,b))
            remaining = pending
            if not changed:
                break
        if on|off == limit:
            yield on
            return
        free = limit & ~(on|off)
        if remaining:
            a,b = min(remaining,key=lambda p: ((p[0]|p[1]) & free).bit_count())
            free &= a|b
        bit = free & -free
        yield from visit(on, off|bit, remaining)
        yield from visit(on|bit, off, remaining)
    yield from visit(0,0,clauses(width))


def contexts(k,f):
    m = 1<<k
    return {4*((f>>(x>>2))&1)+2*((f>>((x>>1)%m))&1)+((f>>(x%m))&1)
            for x in range(4*m)}


def in_family(m,p):
    # The m-bit prefix controls whether to keep the last site of a long run.
    return sum(1 << ((prefix<<4) | tail) for prefix in range(1<<m)
               for tail in range(16)
               if (tail & 3)==3 or ((tail & 14)==14 and (p >> prefix)&1))


def check():
    records = []
    for k in range(1,8):
        tables = sorted(enumerate_tables(k))
        complete = [f for f in tables if len(contexts(k,f))==8]
        essential = [f for f in complete if valid(k,f)]
        for f in essential:
            for r,s in PAIRS:
                verify(k,f,r,s)
        row=dict(width=k,all=len(tables),all_triples=len(complete),essential=len(essential))
        if k==5:
            row['masks']={hex(f): sorted(contexts(k,f)) for f in tables}
        if k==6:
            row['witnesses']=list(map(hex,essential))
        if k==7 and FOUND not in essential:
            raise ValueError('the learned code is missing')
        if k in (6,7):
            m=k-4
            for p in range(1 << (1<<m)):
                separated = [i for i in range(1<<m)
                             if not any(z in format(i,f'0{m}b') for z in ('00','010'))]
                good = all(not (p>>i&1) for i in separated)
                f=in_family(m,p)
                if good!=(f in tables) or (good and p!=0)!=(f in complete):
                    raise ValueError('prefix characterization failed')
        records.append(row)
    if next(r['width'] for r in records if r['all_triples'])!=6:
        raise ValueError('minimum width check failed')
    return records


if __name__=='__main__':
    print(json.dumps(check(),indent=2))
