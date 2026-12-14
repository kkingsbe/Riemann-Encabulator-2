"""An interpreter with a partial result type and exactly one final admission path."""
import ctypes as ct
from dataclasses import dataclass, replace
from functools import lru_cache
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from ..conjectures.domain import leaves
from ..conjectures.evidence import join
from ..depth.audit import leaf, native
from ..scaling.policy import require
from .domain import rules
from .reach import HERE

CHILDREN = {'AB': ('A', 'B'), 'BC': ('B', 'C'), 'CD': ('C', 'D'),
            'ABC': ('AB', 'C'), 'BCD': ('B', 'CD'), 'ABCD': ('AB', 'CD')}
PARTS = tuple(list(CHILDREN)[:-1])
CHARGE = {'E': 1, 'T': 4, 'W': 8}


@lru_cache(None)
def helpers():
    tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    target = Path(tmp.name)/('partial.dll' if os.name == 'nt' else 'partial.so')
    cc = (shutil.which('clang++') or r'C:\Program Files\LLVM\bin\clang++.exe'
          if os.name == 'nt' else os.environ.get('CXX', 'g++'))
    subprocess.run([cc, '-std=c++17', '-O3', '-Wall', '-Wextra', '-shared',
                    *([] if os.name == 'nt' else ['-fPIC']), str(HERE/'partial.cpp'),
                    '-o', str(target)], check=True, cwd=tmp.name)
    lib = ct.CDLL(str(target))
    lib.slide.argtypes = [ct.c_int, ct.c_char_p, ct.c_int, ct.c_char_p, ct.POINTER(ct.c_char)]
    lib.slide.restype = None
    lib.support.argtypes = [ct.c_int, ct.c_char_p, ct.c_int]
    lib.support.restype = ct.c_int
    lib.tempdir = tmp
    return lib


@dataclass(frozen=True, slots=True)
class Pending:
    path: tuple
    table: bytes
    owed: frozenset = frozenset(('E', 'T', 'classes', 'final verification'))


@dataclass(frozen=True, slots=True)
class Verified:
    path: tuple
    width: int
    fingerprint: str


@lru_cache(None)
def premise(i):
    return leaf(*leaves()[i][:2])


def compose(a, b):
    p, q = len(a).bit_length()-1, len(b).bit_length()-1
    require(2 <= p and 2 <= q and p+q <= 17 and len(a) == 1 << p and len(b) == 1 << q,
            'partial width')
    raw = ct.create_string_buffer(1 << (p+q-1))
    helpers().slide(p, a, q, b, raw)
    return raw.raw


def essential(h):
    return h[:len(h)//2] != h[len(h)//2:] and h[::2] != h[1::2]


def support(h, width):
    require(width in (3, 4) and 4 <= len(h) <= 65536, 'support limits')
    return helpers().support(len(h), h, width)


def terminal_cost(k, code):
    # The unchanged enumerator evaluates update and coverage together.
    return (2 if code == 1 else 10) << k


class Trial:
    def __init__(self, path):
        self.path = tuple(path)
        self.rules = rules(path)
        self.bank = {s: Pending((i,), premise(i), frozenset()) for s, i in zip('ABCD', path)}
        self.work = 0

    def build(self, part):
        if part not in self.bank:
            require(part in PARTS, 'proper interval required')
            a, b = [self.build(child) for child in CHILDREN[part]]
            h = compose(a.table, b.table)
            self.work += len(h)
            self.bank[part] = Pending(a.path + b.path, h)
        return self.bank[part]

    def test(self, token, masks):
        part, check = token[:-1], token[-1]
        item = self.build(part)
        h = item.table
        self.work += CHARGE[check]*len(h)
        if check == 'W':
            self.work += len(masks)
            words = support(h, 4)
            return all(words & m for m in masks)
        ok = essential(h) if check == 'E' else support(h, 3) == 255
        if ok:
            self.bank[part] = replace(item, owed=item.owed - {check})
        return ok

    def finish(self):
        a, b = (self.build(child) for child in CHILDREN['ABCD'])
        code, h = join(native(), a.table, b.table, self.rules[0], self.rules[-1])
        k = len(h).bit_length()-1
        self.work += terminal_cost(k, code)
        solution = Verified(self.path, k, sha256(h).hexdigest()) if code == 0 else None
        return code, solution

    def apply(self, plan):
        for token in plan['order']:
            if not self.test(token, plan['masks'].get(token, ())):
                return [token, self.work, None]
        code, result = self.finish()
        return [code, self.work, result.fingerprint if result else None]
