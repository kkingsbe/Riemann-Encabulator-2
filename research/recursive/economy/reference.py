"""Independent local proof by full intermediate words, without partial compilation."""
from functools import lru_cache
import numpy as np

from ..codes.truth import REPS, verify
from ..scaling.policy import require


def digits(f, p):
    return np.fromiter((f >> j & 1 for j in range(1 << p)), dtype=np.uint16)


def slide(table, p, words, n):
    out = np.zeros_like(words)
    for offset in reversed(range(n)):
        out = 2*out + table[(words >> offset) % (1 << p)]
    return out


@lru_cache(500)
def updated(k, r):
    return slide(digits(r, 3), 3, np.arange(4 << k, dtype=np.uint16), k)


@lru_cache(5000)
def first(p, f, q):
    lut = digits(f, p)
    n = 1 << (p+q-1)
    middle = slide(lut, p, np.arange(4*n, dtype=np.uint16), q+2)
    center = middle[:n] % (1 << q)
    return middle, center


def output(p, f, q, g, r, t):
    """Recover the composite and its complete defect mask, then check all local words."""
    require(REPS[r] != REPS[t], 'same dynamics')
    k = p+q-1
    n = 1 << k
    middle, center = first(p, f, q)
    h = digits(g, q)[center]
    require(h[0] == 0, 'not normalized')
    triples = slide(h, k, np.arange(4*n, dtype=np.uint16), 3)
    require(np.array_equal(h[updated(k, r)], digits(t, 3)[triples]), 'identity failure')
    seen = set(triples.tolist())
    missing = sum(1 << j for j in range(8) if j not in seen)
    if np.array_equal(h[::2], h[1::2]):
        missing |= 256
    if np.array_equal(h[:n//2], h[n//2:]):
        missing |= 512
    table = np.packbits(h, bitorder='little').tobytes().hex()
    return missing, table


@lru_cache(None)
def left_words(p, f, q, event):
    full, center = first(p, f, q)
    if event < 8:
        return frozenset(full.tolist())
    step = 1 if event == 8 else len(center)//2
    # Flipping the external input can affect only one of the q windows.
    other = center[np.arange(len(center)) ^ step]
    return frozenset(center[other != center].tolist())


@lru_cache(None)
def right_words(q, g):
    groups = [set() for _ in range(10)]
    for y in range(4 << q):
        text = format(y, f'0{q+2}b')
        out = ''.join(str(g >> int(text[i:i+q], 2) & 1) for i in range(3))
        groups[int(out, 2)].add(y)
    for y in range(1 << q):
        for side, bit in enumerate((1, 1 << (q-1))):
            if ((g >> y) ^ (g >> (y ^ bit))) & 1:
                groups[8+side].add(y)
    return groups


def projection(op, q):
    event, mask = op >> 10, op & 255
    width = q if event >= 8 else q+2
    if mask >= 1 << width:
        return 0
    if event == 9 or op & 256:
        return int(format(mask, f'0{width}b')[::-1], 2)
    return mask


@lru_cache(150000)
def restricted(p, f, q, mask):
    mid = left_words(p, f, q, 0)
    observed = {x & mask for x in mid}
    return {y for y in range(1 << (q+2)) if all(
        ((y >> j) & mask) in observed for j in range(q+3-mask.bit_length()))}


@lru_cache(700000)
def proof(p, f, q, g, op):
    """Return the certified defect, or zero if this instruction cannot reject."""
    event, mask = op >> 10, op & 255
    need = right_words(q, g)
    if event == 10:
        if mask.bit_length() > q+2:
            return 0
        allowed = restricted(p, f, q, mask)
        return next((1 << j for j in range(8) if allowed.isdisjoint(need[j])), 0)
    actual = projection(op, q)
    if not actual:
        return 0
    emitted = {x & actual for x in left_words(p, f, q, event)}
    required = {x & actual for x in need[event]}
    return 1 << event if emitted.isdisjoint(required) else 0


def verify_premises(data):
    """Independent string expansion of every generated six-bit premise."""
    require(len(data['laws']) == len(data['recipes']), 'unmatched derivation')
    for law, recipe in zip(data['laws'], data['recipes']):
        _, f, r, t = law
        parent, i, j, a, b = recipe
        out = 0
        for word in range(64):
            text = format(word, '06b')
            for slot, gate in ((i, a), (j, b)):
                end = len(text)-slot
                bit = gate >> int(text[end-2:end], 2) & 1
                text = text[:end-2]+str(bit)+text[end:]
            out |= (parent >> int(text, 2) & 1) << word
        require(out == f and verify(6, f, r, t), 'shorter premise')
