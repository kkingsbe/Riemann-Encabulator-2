"""Shape, native/scalar agreement, historical parity, isolation and falsification."""
import copy
import gzip
import json
from random import Random
import unittest
from unittest.mock import patch

import numpy as np

from ..codes.truth import REPS, verify
from ..discovery.independent import loss, solve
from . import bank, experiment as X, policy as P
from .audit import verify_block
from .native import HERE, evaluate, library
from .run import sources


class NativeTests(unittest.TestCase):
    def test_six_bit_loss(self):
        rng = Random(700)
        for i in range(512):
            r, s = rng.randrange(256), rng.randrange(256)
            g = [0, 1, 1 << 62, (1 << 63)-1][i] if i < 4 else rng.getrandbits(63)
            self.assertEqual(library().loss6(r, s, g), loss(6, r, s, g))
        for r, s, f in json.loads((HERE/'bank.json').read_bytes())['6']:
            self.assertEqual(library().loss6(r, s, f >> 1), 0)
            self.assertEqual(loss(6, r, s, f >> 1), 0)
            self.assertTrue(verify(6, f, r, s))

    def test_search(self):
        rng = Random(701)
        codes = P.STRONG + [rng.getrandbits(64) for _ in range(5)]
        for w in X.WIDTHS:
            rows = [(w, 42, 34, rng.getrandbits(64), b) for b in (4, *X.BUDGETS)]
            ref = [[solve(code, row) for row in rows] for code in codes]
            self.assertEqual(evaluate(codes, rows).tolist(), ref)
            self.assertEqual(evaluate(codes[::-1], rows).tolist(), ref[::-1])

    def test_validation(self):
        for row in [(6, 256, 4, 1, 96), (7, 1, 2, 1, 4), (6, 1, 2, -1, 4),
                    (6, 1, 2, 1, 3), (6, 1, 2, 1, 4097), (0, 0, 0, 0, 96)]:
            with self.assertRaises(ValueError):
                evaluate([0], [row])
        with self.assertRaises(ValueError):
            evaluate([0], [(6, 1, 2, 3, 4), (4, 1, 2, 3, 4)])


class ProtocolTests(unittest.TestCase):
    def test_rebuild(self):
        data = bank.build()
        self.assertEqual(data, {int(k): v for k, v in json.loads((HERE/'bank.json').read_bytes()).items()})
        self.assertEqual([len(v) for v in data.values()], [158, 142, 161])
        shared, full, unmatched = bank.banks()
        self.assertEqual((len(shared), sum(map(len, shared.values()))), (19, 86))
        for w in full:
            for a in full[w]:
                common = set(shared.get(a, []))
                other = set(unmatched[w].get(a, []))
                self.assertEqual(common | other, set(full[w][a]))
                self.assertFalse(common & other)

    def test_matching(self):
        for i in range(5):
            sets = bank.split(i)
            self.assertEqual(len(set(sets['train'] + sets['adapt'] + sets['held'])), 30)
            tape = None
            for name, rows, _, _ in X.problems(sets, i):
                if name == 'graphs':
                    continue
                self.assertFalse({REPS[r] for _, r, *_ in rows} & set(sets['train'] + sets['adapt']))
                if not name.startswith('extra'):
                    current = [row[1:4] for row in rows]
                    self.assertEqual(len(current), 48)
                    if tape is None:
                        tape = current
                    self.assertEqual(tape, current)

    def test_legacy_fit(self):
        # Replay a sealed Study 6C training run with its exact original split
        # and random-key scheme. All four final weight vectors must match.
        with gzip.open(HERE.parent/'memory/replication/fit.json.gz') as f:
            archive = json.load(f)
        original = archive['runs'][0]
        real_key = P.key
        def old_key(*args):
            if args[0] == 'study7-fit':
                return real_key('replication', *args[1:])
            if len(args) == 3:
                return real_key(args[0], 'practice', *args[1:])
            return real_key(*args)
        with patch.object(P, 'split', return_value=original['split']), patch.object(P, 'key', old_key):
            fit = P.train((0, archive['seed']))
        for a in P.ARMS:
            self.assertEqual(fit['weights'][a], original['snapshots'][a])

    def test_frozen_deployment(self):
        blank = {a: [0]*P.DIM for a in P.ARMS}
        initial = copy.deepcopy(blank)
        for strong in (False, True):
            inputs = blank, bank.split(37)['adapt'], 53, strong
            result = P.deploy(*inputs)
            self.assertEqual(P.deploy(*inputs), result)
            self.assertEqual(len({result['selected'][a] for a in P.ARMS}), 1)
            self.assertIn(result['selected']['unedited'], P.STRONG if strong else P.fresh(P.key(53, 'pupils')))
        self.assertEqual(initial, blank)

    def test_corrupted_evidence(self):
        r, s, f = json.loads((HERE/'bank.json').read_bytes())['6'][0]
        rows = [(6, r, s, 17, 96)]
        groups = {start: [dict(selected=dict.fromkeys(X.POLICIES, 42))]*12 for start in X.STARTS}
        record = dict(rows=rows, graph=[], hits=[[0, 0, f >> 1, 4]],
                      totals={start: dict.fromkeys(X.POLICIES, 12) for start in X.STARTS})
        args = rows, [], None, [42], groups
        verify_block(record, *args)
        for hits in [[], record['hits']*2, [[0, 0, 0, 4]], [[0, 0, f >> 1, 97]]]:
            with self.assertRaises(ValueError):
                verify_block(dict(record, hits=hits), *args)

    def test_paired_decisions(self):
        contrasts = {f'{k}/{n}': np.full(8, val)
                     for k in ('six', 'six_minus_four') for n, val in zip(X.BUDGETS, (0.1, 0.25, 0.5))}
        contrasts['six_minus_four/512'] *= -1
        result = X.inference(contrasts)
        self.assertEqual(result['decisions']['96'], dict(scaling=True, useful=False))
        self.assertEqual(result['decisions']['256'], dict(scaling=True, useful=True))
        self.assertFalse(result['decisions']['512']['scaling'])
        self.assertFalse(result['consistent_scaling'])
        self.assertAlmostEqual(result['level'], 99.1666666667)

    def test_source_lock(self):
        self.assertEqual(sources(), json.loads((HERE/'results/lock.json').read_bytes()))
