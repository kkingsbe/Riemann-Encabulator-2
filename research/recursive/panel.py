"""Exact, independent certificate for a common set of critical test rings."""
import argparse
from collections import Counter
from hashlib import sha256
import importlib.util
import json
from math import gcd
from pathlib import Path

HERE = Path(__file__).resolve().parent


def imported(path):
    spec = importlib.util.spec_from_file_location(path.stem, HERE / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rank(rows):
    basis = {}
    for row in rows:
        v = list(row)
        for i in range(len(v)):
            if not v[i]:
                continue
            if i not in basis:
                d = gcd(*v)
                basis[i] = [a // d for a in v]
                break
            p = basis[i]
            v = [p[i]*a - v[i]*b for a,b in zip(v,p)]
    return len(basis)


def critical(s):
    return (isinstance(s, str) and len(s)>0 and set(s)<=set("01")
            and 2*sum(a!=b for a,b in zip(s,s[1:]+s[:1]))==len(s))


def update(rule, word):
    w = word[-1]+word+word[0]
    return ''.join(str((rule >> int(w[i:i+3], 2)) & 1) for i in range(len(word)))


def difference(rule, word, width=4):
    row = [0]*(1<<width)
    for sign, s in ((-1,word),(1,update(rule,word))):
        s = s*(2+width//len(s))
        for j in range(len(word)):
            row[int(s[j:j+width],2)] += sign
    return row


def all_rings(rule, width=4):
    # A closed walk in the (width+1)-bit overlap graph represents a periodic word.
    # The defect sum vanishes on every walk iff the edge weights are gradients.
    # Project out gradients by integrating along one path from 0 to each vertex.
    n = 1 << (width+1)
    edges = []
    for e in range(2*n):
        s = format(e, f"0{width+2}b")
        v = [0]*(1<<width)
        v[int(update(rule,s)[1:-1],2)] += 1
        v[int(s[1:-1],2)] -= 1
        edges.append(v)
    phi = [list(map(sum, zip(*(edges[v>>i] for i in range(width+1))))) for v in range(n)]
    return rank([[d+a-b for d,a,b in zip(row,phi[e//2],phi[e%n])]
                 for e,row in enumerate(edges)])


def certify(rings):
    if not isinstance(rings,list) or len(rings)!=8 or not all(map(critical,rings)):
        raise ValueError("Expected eight critical binary rings")
    # Compare also with the original Encabulator Boolean-polynomial algorithm.
    reference = imported(Path('../accumulation/ca/verify.py'))
    ranks = []
    for rule in range(256):
        target = all_rings(rule)
        observed = rank(difference(rule,s) for s in rings)
        if target != observed or reference.algebra(rule,4)[0]!=target:
            raise ValueError(f"Coverage failed at rule {rule}: rank {observed} vs {target}")
        ranks.append(target)
    if ranks[0] != 8:
        raise ValueError("Lower-bound witness missing")
    return dict(width=4, rules=len(ranks), lower_bound=ranks[0],
                lengths=[len(s) for s in rings], sites=sum(map(len,rings)),
                rank_histogram=dict(sorted(Counter(ranks).items())),
                ranks_sha256=sha256(bytes(ranks)).hexdigest())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file',nargs='?',type=Path,default=HERE/'panel.json')
    print(json.dumps(certify(json.loads(parser.parse_args().file.read_text())),indent=2))
