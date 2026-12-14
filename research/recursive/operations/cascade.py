"""Post-assessment census. Do verified three-leaf statements enable a strict join?"""
import argparse
from collections import Counter, defaultdict
import ctypes as ct
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

from ..conjectures.audit import reviewer as check_three
from ..conjectures.domain import REPS, leaves, read, validate_leaves
from ..conjectures.evidence import join
from ..conjectures.run import evidence, keep, record
from ..depth.audit import leaf, native
from ..scaling.policy import digest, require
from .audit import inspect
from .domain import rules
from .engine import Trial
from .reach import OUT, TARGETS, corridor
from .run import deploy, validate


def chains():
    """Enumerate all shapes together, without selecting from the sampled panels."""
    rows = leaves()
    _, ids = corridor()
    validate_leaves(ids)
    outgoing = defaultdict(list)
    for i in ids:
        outgoing[rows[i][2]].append(i)
    for a in ids:
        r = REPS[rows[a][2]]
        if r not in (36, 72):
            continue
        for b in outgoing[rows[a][3]]:
            for c in outgoing[rows[b][3]]:
                for d in outgoing[rows[c][3]]:
                    if (r, REPS[rows[d][3]]) in TARGETS:
                        yield a, b, c, d


def library(out):
    fn = check_three()
    bank, status = {}, Counter()
    for suffix in sorted({path[1:] for path in chains()}):
        b, c, d = [leaves()[i] for i in suffix]
        k = b[0]+c[0]+d[0]-2
        require(b[3] == c[2] and c[3] == d[2] and REPS[b[2]] != REPS[d[3]], 'suffix')
        raw = ct.create_string_buffer(1 << k)
        code = fn(*b[:2], *c[:2], *d[:2], b[2], d[3], raw)
        require(code in (0, 1, 2), 'identity')
        status[str(code)] += 1
        if not code:
            m = [k, b[2], d[3], sha256(raw.raw).hexdigest()]
            key = digest(m)
            slot = bank.setdefault(key, dict(statement=m, table=raw.raw.hex(), derivations=[]))
            require(slot['table'] == raw.raw.hex(), 'collision')
            slot['derivations'].append(list(suffix))
    path = out/'suffixes.json.gz'
    key = keep(path, dict(counts=dict(status), bank=bank), path.exists())
    print('Three-leaf library', key[:12], dict(status), len(bank), flush=True)


def restore(out):
    lib = evidence(out/'suffixes.json.gz')
    lookup = {}
    for key, slot in lib['bank'].items():
        k, r, t, fingerprint = slot['statement']
        h = bytes.fromhex(slot['table'])
        require(len(h) == 1 << k and sha256(h).hexdigest() == fingerprint and
                key == digest(slot['statement']), 'bad saved table')
        for path in slot['derivations']:
            b, c, d = [leaves()[i] for i in path]
            require(b[3] == c[2] and c[3] == d[2] and b[2] == r and d[3] == t
                    and REPS[r] != REPS[t], 'recipe')
            _, bc = join(native(), leaf(*b[:2]), leaf(*c[:2]), r, c[3])
            status, actual = join(native(), bc, leaf(*d[:2]), r, t)
            require(status == 0 and actual == h and tuple(path) not in lookup, 'failed reload')
            lookup[tuple(path)] = (key, h)
    return lib, lookup


def census(out):
    lock = validate(out)
    obj = read(out/'fit.json')
    require(obj['lock'] == lock and digest(obj) == read(out/'seed.json')['fit'], 'fit binding')
    _, program = deploy('compiled', obj)
    lib, lookup = restore(out)
    fn = native()

    @lru_cache(None)
    def extend(a, key):
        k, s, t, _ = lib['bank'][key]['statement']
        p, f, r, u = leaves()[a]
        require(u == s and REPS[r] != REPS[t] and k+p-1 <= 22, 'strict extension')
        raw = ct.create_string_buffer(1 << (p+k-1))
        h = bytes.fromhex(lib['bank'][key]['table'])
        code = fn(p, leaf(p, f), k, h, r, t, raw)
        require(code in (0, 1, 2), 'extension failed')
        return sha256(raw.raw).hexdigest() if code == 0 else None

    sizes, wins, shapes = Counter(), Counter(), Counter()
    tables, by_suffix = defaultdict(set), defaultdict(set)
    recipes = []
    for path in chains():
        r, s, u, v, t = rules(path)
        shape = ''.join(str(leaves()[i][0]) for i in path)
        k = sum(map(int, shape))-3
        cell = REPS[r], k
        sizes[cell] += 1
        saved = lookup.get(path[1:])
        expected = extend(path[0], saved[0]) if saved else None
        result = Trial(path).apply(program)[2]
        require(result == expected, 'strict suffix and compiled route disagree')
        if not result:
            continue
        _, code, natural, flags = inspect(path)
        require(code == 0 and natural == result, 'natural-order full check')
        require(REPS[u] == REPS[t] and flags['AB'][1] and not flags['AB'][2], 'defect')
        wins[cell] += 1
        shapes[shape] += 1
        tables[cell].add((r, t, result))
        by_suffix[saved[0]].add(REPS[r])
        recipes.append([list(path), saved[0], result])
    require(sum(sizes.values()) == 273760, 'incomplete population')
    file = out/'recipes.json.gz'
    report = dict(population=sum(sizes.values()), successes=len(recipes), library=digest(lib),
                  accepted_suffixes=lib['counts']['0'], suffixes=sum(lib['counts'].values()),
                  distinct_suffixes=len(lib['bank']), productive=len(by_suffix),
                  shared=sum(len(v) == 2 for v in by_suffix.values()), shapes=dict(shapes),
                  extensions=extend.cache_info().misses, recipes=keep(file, recipes, file.exists()),
                  widths=[[r, k, sizes[r, k], wins[r, k], len(tables[r, k])]
                          for r, k in sorted(sizes)])
    print(report, flush=True)
    record(out/'cascade.json', report, (out/'cascade.json').exists())


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action', choices=('library', 'census'))
    ap.add_argument('--out', type=Path, default=OUT)
    args = ap.parse_args()
    (library if args.action == 'library' else census)(args.out)
