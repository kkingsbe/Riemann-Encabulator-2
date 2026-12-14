"""Build paired event records using the independent exhaustive checker from 8H-A2."""
import ctypes as ct
from dataclasses import dataclass
from hashlib import sha256

from ..codes.truth import REPS
from ..depth.audit import leaf, native
from ..scaling.policy import require
from .domain import anchors, leaves, rule_path, validate_leaves


@dataclass(frozen=True, slots=True)
class Partial:
    width: int
    low: bool
    high: bool
    triples: int
    words: int
    distinct: bool

    @property
    def full(self):
        return self.low and self.high and self.triples == 255 and self.distinct

    @property
    def pending(self):
        return [label for label, ok in [('low', self.low), ('high', self.high),
                ('coverage', self.triples == 255), ('classes', self.distinct)] if not ok]


def reverse(x, n):
    return int(format(x, '0%db' % n)[::-1], 2)


R4 = tuple(reverse(i, 4) for i in range(16))


def describe(k, r, t, h):
    # In the enumerator the low input coordinate is the highest index bit.
    size = len(h)
    require(size == 1 << k and h[0] == 0, 'intermediate table')
    lo = h[:size//2] != h[size//2:]
    hi = h[::2] != h[1::2]
    words = 0
    mask = size-1
    for x in range(8*size):
        v = (h[x >> 3] << 3) | (h[x >> 2 & mask] << 2) | (h[x >> 1 & mask] << 1) | h[x & mask]
        words |= 1 << R4[v]
        if words == 65535:
            break
    triples = sum(1 << i for i in range(8) if words & (257 << i))
    return Partial(k, lo, hi, triples, words, REPS[r] != REPS[t])


def join(fn, a, b, r, t):
    p, q = len(a).bit_length()-1, len(b).bit_length()-1
    require(len(a) == 1 << p and len(b) == 1 << q and 2 <= p <= 11 and 2 <= q <= 11,
            'width')
    h = ct.create_string_buffer(1 << (p+q-1))
    code = fn(p, a, q, b, r, t, h)
    require(code in (0, 1, 2), 'failed exhaustive check')
    return code, h.raw


def encode(x):
    return [x.width, x.low, x.high, x.triples, x.words, x.distinct]


def measure(paths, training=False):
    rows = leaves()
    keys = {i for path in paths for i in path}
    validate_leaves(keys)
    base = {i: leaf(*rows[i][:2]) for i in keys}
    fn = native()
    halves, records = {}, []
    for path in paths:
        i, j, l = path
        r, _, _, t = rule_path(path)
        for a, b in ((i, j), (j, l)):
            if (a, b) not in halves:
                u, v = rows[a][2], rows[b][3]
                code, h = join(fn, base[a], base[b], u, v)
                rec = describe(rows[a][0]+rows[b][0]-1, u, v, h)
                require((0 if rec.low and rec.high and rec.triples == 255 else
                         2 if rec.low and rec.high else 1) == code, 'partial disagreement')
                halves[a, b] = (rec, h)
        # The spectrum of each intermediate is evidence, never permission to skip a final check.
        code, table = join(fn, halves[i, j][1], base[l], r, t)
        k = len(table).bit_length()-1
        records.append([i, j, l, k, code, sha256(table).hexdigest()])
    if training:
        anchor, older = anchors()
        require(tuple(records[0][:3]) == anchor and records[0][4] == 0, 'lost bridge')
        for i, j, event in older:
            x = halves[i, j][0]
            # Earlier masks use the low input for event 8 and the high input for 9.
            absent = event < 8 and not (x.triples & (1 << event))
            require(absent or (event == 8 and not x.low) or (event == 9 and not x.high),
                    'historical failure mismatch')
    return dict(partials=[[a, b, *encode(v)] for (a, b), (v, _) in sorted(halves.items())],
                paths=records)


def unpack(evidence):
    return {(a, b): Partial(*args) for a, b, *args in evidence['partials']}
