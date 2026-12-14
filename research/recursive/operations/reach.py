"""Can four leaves reach a family relation unavailable to any strict tree?"""
from collections import Counter
from functools import lru_cache
import ctypes as ct
import gzip
import json
from pathlib import Path

from ..conjectures.domain import REPS, leaves, read, validate_leaves
from ..conjectures.evidence import join, describe
from ..conjectures.run import keep, record
from ..depth.audit import all_pairs, leaf, native, statement
from ..depth.closure import close
from ..depth.symbolic import Diagram, Map
from ..scaling.policy import require

HERE = Path(__file__).resolve().parent
OUT = HERE/'results'
PILOTS = ((321, 105, 78, 69), (539, 105, 78, 69))
TARGETS = {(72, 200), (36, 200)}


def families(pairs):
    return {(REPS[r], REPS[t]) for r, t in pairs}


def history():
    base = families((r, t) for k, f, r, t in leaves())
    with gzip.open(HERE/'../depth/results/graph.json.gz') as f:
        depth = families((r, t) for _, r, t, _ in json.load(f)['maps'])
    with gzip.open(HERE/'../certificates/results/library.jsonl.gz') as f:
        certificates = families((x['r'], x['t']) for line in f if 'id' in (x := json.loads(line)))
    b = read(HERE/'../conjectures/results/summary.json')
    prior = {tuple(t) for p in b['panels'].values() for t in p['arms']['direct']['families']}
    return base, base | depth | certificates | prior


def corridor():
    edges = {(r, t) for _, _, r, t in leaves()}

    def expand(roots, graph):
        result = {i for i in range(256) if REPS[i] in roots}
        while True:
            more = {b for a, b in graph if a in result} - result
            if not more:
                return result
            result.update(more)

    nodes = expand({r for r, t in TARGETS}, edges) & expand(
        {t for r, t in TARGETS}, {(t, r) for r, t in edges})
    ids = [i for i, (_, _, r, t) in enumerate(leaves()) if r in nodes and t in nodes]
    return nodes, ids


@lru_cache(4096)
def sensitive(a, q):
    """All possible continuations after a low-bit change, packed in reverse order."""
    n = len(a)//2
    words = [1]*n
    for j in range(q-1):
        words = [(words[s//2] << (a[s] << j)) |
                 (words[(s+n)//2] << (a[s+n] << j)) for s in range(n)]
    result = 0
    for s in range(n):
        if a[2*s] != a[2*s+1]:
            result |= words[s]
    return result


@lru_cache(4096)
def reverse(a):
    return bytes(a[int(format(i, '0%db' % (len(a).bit_length()-1))[::-1], 2)]
                 for i in range(len(a)))


@lru_cache(4096)
def contexts(b):
    q = len(b).bit_length()-1
    return sum(1 << int(format(i, '0%db' % (q-1))[::-1], 2)
               for i in range(len(b)//2) if b[2*i] != b[2*i+1])


def endpoints(a, b):
    q = len(b).bit_length()-1
    return bool(sensitive(a, q) & contexts(b) and
                sensitive(reverse(a), q) & contexts(reverse(b)))


def check_closure(rows, data):
    """Rebuild every generation independently using full tables and ordered pairs."""
    fn = native()
    bank = [leaf(k, f) for k, f, _, _ in rows]
    maps = [statement(k, r, t, table) for (k, f, r, t), table in zip(rows, bank)]
    index = {tuple(m): i for i, m in enumerate(maps)}
    sizes, cut = [len(bank)], 0
    require(data['stop'] == 'closed' and data['waves'] and len(index) == len(bank), 'open')
    for wave in data['waves']:
        top = len(bank)
        possible = all_pairs(maps, cut, top)
        require(top > cut, 'extra generation')
        for a, b, status, dest, _ in wave:
            require((a, b) in possible, 'unexpected proposal')
            possible.remove((a, b))
            p, r, _, _ = maps[a]
            q, _, t, _ = maps[b]
            k = p + q - 1
            active = endpoints(bank[a], bank[b])
            if k > 15 and not active:
                require(status == 'endpoint' and dest == -1, 'path failure')
                continue
            require(k <= 22, 'enumeration bound')
            buf = ct.create_string_buffer(1 << k)
            code = fn(p, bank[a], q, bank[b], r, t, buf)
            require(code in (0, 1, 2), 'identity or zero')
            require(active == (code != 1), 'path mismatch')
            if code:
                require(dest == -1 and status == ('endpoint' if code == 1 else 'triple'), 'reject')
                continue
            m = statement(k, r, t, buf.raw)
            old = index.get(tuple(m))
            if old is None:
                require(status == 'new' and dest == len(bank), 'insertion')
                index[tuple(m)] = dest
                maps.append(m)
                bank.append(buf.raw)
            else:
                require(status == 'duplicate' and dest == old and bank[old] == buf.raw, 'duplicate')
        require(not possible, 'missing pairs')
        sizes.append(len(bank))
        cut = top
    require(cut == len(bank) and maps == data['maps'], 'unsaturated')
    require(not TARGETS & families((r, t) for k, r, t, h in maps), 'strict witness')
    return sizes


def witness(path):
    rows = [leaves()[i] for i in path]
    d = Diagram()
    m, *rest = [d.admit(*row) for row in rows]
    for b in rest:
        require(m.t == b.r, 'literal alignment')
        m = Map(m.k + b.k - 1, m.r, b.t, d.substitute(m.h, b.h))
    d.check_identity(m)
    require(d.shape(m) == 'valid', 'symbolic witness')
    fn = native()
    a, b, c, e = [leaf(k, f) for k, f, _, _ in rows]
    rules = [rows[0][2]] + [row[3] for row in rows]
    r, t, u = rules[0], rules[2], rules[4]
    _, prefix = join(fn, a, b, r, t)
    _, suffix = join(fn, c, e, t, u)
    code, raw = join(fn, prefix, suffix, r, u)
    require(code == 0 and statement(m.k, r, u, raw) == d.statement(m), 'enumerated witness')
    partial = describe(len(prefix).bit_length()-1, r, t, prefix)
    return dict(path=list(path), rules=rules, prefix_owed=partial.pending,
                prefix_triples=partial.triples, final=d.statement(m))


def preflight(out=OUT, replay=False):
    out.mkdir(exist_ok=True, parents=True)
    nodes, ids = corridor()
    validate_leaves(ids)
    rows = [leaves()[i] for i in ids]
    data, _ = close(rows, budget=40000)
    sizes = check_closure(rows, data)
    examples = [witness(path) for path in PILOTS]
    base, prior = history()
    require(families((x['rules'][0], x['rules'][-1]) for x in examples) == TARGETS
            and not TARGETS & prior, 'old or missing target')
    report = dict(nodes=sorted(nodes), indices=ids, sizes=sizes, base=len(base), prior=len(prior),
                  attempts=[len(w) for w in data['waves']], width=max(m[0] for m in data['maps']),
                  outcomes=dict(Counter(row[2] for w in data['waves'] for row in w)),
                  witnesses=examples, closure=keep(out/'closure.json.gz', data, replay))
    record(out/'reach.json', report, replay)
    print('Strict closure', sizes, 'four-map witnesses', examples, flush=True)
    return report


if __name__ == '__main__':
    preflight()
