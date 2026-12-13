"""Binary sliding-block coordinates, all-ring identities and a scalar verifier."""
import ctypes as ct
from functools import lru_cache
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
TRIVIAL = {0, 255, 170, 85, 204, 51, 240, 15}  # constants and unary rules


def orbit(r):
    flip = lambda x: 255 - int(f'{x:08b}'[::-1], 2)
    rev = sum(((r >> int(f'{j:03b}'[::-1], 2)) & 1) << j for j in range(8))
    return min(r, rev, flip(r), flip(rev))


REPS = bytes(map(orbit, range(256)))
RULES = tuple(r for r in range(256) if r not in TRIVIAL)
FAMILIES = tuple(sorted({REPS[r] for r in RULES}))
SKIP = bytes(int(x in TRIVIAL) for x in range(256))


def valid(k, f):
    """Fix the global output color and require essential left and right inputs."""
    if type(k) != int or not 2 <= k <= 7 or type(f) != int:
        return False
    n = 1 << k
    if f <= 0 or f.bit_length() > n or f & 1:
        return False
    return bool((f ^ (f >> 1)) & (((1 << n)-1)//3)) and bool(
        (f ^ (f >> (n//2))) & ((1 << (n//2))-1))


def table(k, f):
    return bytes((f >> i) & 1 for i in range(1 << k))


@lru_cache(None)
def updates(k):
    # A (k+2)-word as an integer, most significant bit on the left.
    return bytes(sum(((r >> ((x >> i) & 7)) & 1) << i for i in range(k))
                 for r in range(256) for x in range(4 << k))


@lru_cache(None)
def native():
    with tempfile.TemporaryDirectory() as tmp:
        lib = Path(tmp)/'local.so'
        subprocess.run(['cc', '-std=c11', '-O3', '-fPIC', '-shared',
                        str(HERE/'scan.c'), '-o', str(lib)], check=True)
        fun = ct.CDLL(str(lib)).scan
        fun.argtypes = [ct.c_int]*3 + [ct.c_char_p]*5 + [ct.POINTER(ct.c_int16)]
        fun.restype = None
        return fun


def scan(k, encodings, rules):
    """Return lists of (source, target) for every encoding, including misses."""
    if not rules or not all(type(r) == int and r in RULES for r in rules):
        raise ValueError('expected nontrivial sources')
    if not all(valid(k, f) for f in encodings):
        raise ValueError('invalid code')
    n, nr = len(encodings), len(rules)
    out = (ct.c_int16*(n*nr))()
    buf = b''.join(table(k, f) for f in encodings)
    native()(k, n, nr, bytes(rules), updates(k), REPS, SKIP, buf, out)
    return [[(r, s) for r, s in zip(rules, out[i*nr:(i+1)*nr]) if s >= 0]
            for i in range(n)]


@lru_cache(maxsize=16000)
def verify(k, f, r, s):
    """Independent string implementation. Reject malformed or vacuous laws."""
    if not valid(k, f) or any(type(z) != int or z not in RULES for z in (r, s)):
        raise ValueError('malformed')
    if orbit(r) == orbit(s):
        raise ValueError('same dynamics up to symmetry')
    lookup = {format(i, f'0{k}b'): str((f >> i) & 1) for i in range(1 << k)}
    lut = [str((r >> i) & 1) for i in range(8)]
    reached = set()
    for x in range(1 << (k+2)):
        word = format(x, f'0{k+2}b')
        image = ''.join(lut[int(word[i:i+3], 2)] for i in range(k))
        context = ''.join(lookup[word[i:i+k]] for i in range(3))
        reached.add(context)
        if int(lookup[image]) != (s >> int(context, 2)) & 1:
            raise ValueError(f'counterexample at {word}')
    if len(reached) != 8:
        raise ValueError('unobserved neighborhood')
    return True


def catalogue():
    for k in (2, 3, 4):
        fs = [v for v in range(2, 1 << (1 << k), 2) if valid(k, v)]
        for f, laws in zip(fs, scan(k, fs, RULES), strict=True):
            for r, s in laws:
                verify(k, f, r, s)
                yield k, f, r, s
