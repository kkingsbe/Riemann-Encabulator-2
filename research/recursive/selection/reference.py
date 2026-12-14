"""Independent reconstruction of masks, calibration, group forecasts and certificates."""
from collections import Counter
from functools import lru_cache

from ..economy.audit import infer
from ..economy.domain import lemmas, row, samples, split
from ..economy.reference import first, proof
from ..scaling.policy import digest, key, require
from .experiment import FIT, TUNE


def menu(end, window):
    options = [(), (10255,), (8207, 9231, 10271)]
    ends = (8192+end, 9216+end) if end else ()
    slide = (10240+window,) if window else ()
    for code in (ends, slide, ends+slide):
        options.append(code if code not in options else ())
    return options


@lru_cache(None)
def verification(args, defect):
    """Direct cost excluding the optional source-update cache fill on a hit."""
    p, f, q, g, r, t = args
    n = 1 << (p+q-1)
    _, middle = first(p, f, q)
    table = bytes((g >> x) & 1 for x in middle.tolist())
    units = n*(q+2)
    for half in (1, n//2):
        for x in range(n):
            if x & half:
                continue
            units += 2
            if table[x] != table[x+half]:
                break
        else:
            require(defect & (256 if half == 1 else 512), 'endpoint')
            return units
    if defect:
        require(0 < defect < 256, 'invalid defect')
        return units+12*n
    seen = set()
    for x in range(n*4):
        seen.add(tuple(table[(x >> j) % n] for j in range(3)))
        units += 3
        if len(seen) == 8:
            break
    require(len(seen) == 8, 'missing triple')
    return units+1+24*n


def check_fit(record, seed, truth):
    base = key(seed, record['i'])
    families = split(key(base, 'families'))
    require(record['groups'] == families and len(set(sum(families.values(), []))) == 24, 'split')
    for group, field, n in [('fit', 'training', FIT), ('tune', 'tuning', TUNE)]:
        require(samples(families[group], key(base, group), n) == list(map(tuple, record[field])), 'draw')
    votes = Counter()
    for z in record['training']:
        votes.update(infer(row(lemmas(), z), truth[tuple(z)]))
    slate = sorted(votes, key=lambda c: (-votes[c], c))[:6]
    end = next((c%256 for c in slate if c >= 8192), 0)
    mask = next((c%256 for c in slate if c < 8192), 0)
    window = mask//(mask & -mask) if mask else 0
    m = record['model']
    require(len(m) == 35 and m[1:10] == [len(slate)]+slate+[0]*(6-len(slate))+[end, window],
            'discovery drift')
    require(record['restored'] == digest(m) and m[34] > m[0] > 0, 'restore or cost')
    programs = menu(end, window)
    bins = [[0]*6 for _ in range(2)]
    for z in record['tuning']:
        args = row(lemmas(), z)
        p, f, q, g = args[:4]
        totals = bins[sparse(p, f)]
        totals[0] += 1
        for j, code in enumerate(programs):
            if any(proof(p, f, q, g, op) for op in code):
                defect = truth[tuple(z)]
                require(defect, 'invalid calibration rejection')
                totals[j] += verification(args, defect)
    require(m[10:22] == sum(bins, []), 'calibration savings')
    n = len(record['tuning'])
    for i, counts in enumerate(bins):
        mean = [0]+[(counts[j]*n+4*(bins[0][j]+bins[1][j]))//(n*(counts[0]+4)) for j in range(1,6)]
        require(m[22+6*i:28+6*i] == mean, 'rate mismatch')
    return programs


def sparse(p, f):
    return int(f.bit_count() <= 2**(p-2) or f.bit_count() >= 3*2**(p-2))


def groups(choices, laws):
    buckets = {}
    for z in choices:
        p, f = laws[z[0]][:2]
        buckets.setdefault((p, f), []).append(z)
    return list(buckets.values())


class Policy:
    def __init__(self, model, programs):
        self.m = model
        self.programs = programs
        self.known = set()

    def forecast(self, batch, code):
        p, f, q = batch[0][:3]
        m = len(batch)
        cost = 0
        extra = set()
        for op in code:
            cost += m
            out = op >= 10240
            span = (op%256).bit_length()
            width = q+2*out
            if span > width:
                continue
            size = 2**width
            lookup = 2**(p+span-1)
            if ('a', p, f, q, op) not in self.known:
                key_a = ('w', p, f, span)
                if key_a not in self.known and key_a not in extra:
                    cost += lookup*(1+span)
                    extra.add(key_a)
                cost += 1+2**span+lookup*(3-int(out))
                cost += size*(2+(width-span if out else 0))
            if out not in extra:
                cost += sum(('b', q, args[3], out) not in self.known for args in batch)*size*(5-int(out))
                extra.add(out)
            cost += m*(2+(8 if out else 1)*((size+63)//64))
        return cost

    def choose(self, batch, blocked=False):
        p, f, q = batch[0][:3]
        scale = len(batch)*2**(p+q-9)
        start = 22+6*sparse(p, f)
        scores = [0]
        for j in range(1, 3 if blocked else 6):
            code = self.programs[j]
            gross = scale*self.m[start+j]
            scores.append(gross-self.forecast(batch, code) if gross and code else 0)
        return scores.index(max(scores))

    def compile(self, args, action, stop):
        p, f, q, g = args[:4]
        for op in self.programs[action]:
            out = op >= 10240
            span = (op%256).bit_length()
            if span <= q+2*out:
                self.known.update((('a', p, f, q, op), ('w', p, f, span), ('b', q, g, out)))
            if op == stop:
                break
