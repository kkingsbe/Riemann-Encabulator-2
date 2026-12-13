"""Adversarial checks for the library, assessment boundary and exact claims."""
from copy import deepcopy
from unittest import TestCase

import numpy as np

from ..codes.truth import REPS, verify
from ..scaling.bank import banks
from ..scaling.native import evaluate as original
from ..scaling.policy import EXPERT, digest
from . import family
from .audit import inspect
from .discovery import ARMS, evaluate, train
from .experiment import export, scores, summary, test as assess
from .native import HERE, scan, solve
from .reachability import Tables
from .reference import independent, substitute
from .run import load, sources
from .tools import RESERVED, chains, compose, expand, split, transfer


class Tools(TestCase):
    def test_checked_composition(self):
        valid = set()
        bad = 0
        for a, b, c, ok in chains(6):
            self.assertEqual(c, compose(a, b))
            if ok:
                self.assertTrue(verify(*c))
                valid.add(c[2:])
            else:
                bad += 1
                with self.assertRaises(ValueError):
                    verify(*c)
        self.assertEqual(len(valid), 49)
        self.assertGreater(bad, 0)
        with self.assertRaises(ValueError):
            compose(a, a)

    def test_splits(self):
        self.assertEqual(len(transfer()), 28)
        for i in range(80):
            groups = split(i)
            self.assertEqual(list(map(len, groups.values())), [10, 5, 5, 6])
            union = {v for vs in groups.values() for v in vs}
            self.assertEqual(len(union), 26)
            self.assertTrue(union.isdisjoint(RESERVED))
            self.assertTrue(all(REPS[r] not in union for r, s in transfer()))
        self.assertTrue(set(transfer()).isdisjoint(p for v in banks()[1][6].values() for p in v))

    def test_independent_constructors(self):
        self.assertEqual(expand(4, 65522), substitute(4, 65522))
        self.assertEqual(expand(5, 4294967282), substitute(5, 4294967282))
        with self.assertRaises(ValueError):
            expand(4, 3)

    def test_columns(self):
        fs = [2, 4, 170, 1244, 65522]
        bank = Tables(4, fs)
        for r in [186, 214, 242]:
            expected = []
            for f in fs:
                try:
                    verify(4, f, r, 250)
                    expected.append(f)
                except ValueError:
                    pass
            self.assertEqual(bank.matches(r, 250), len(expected))
            self.assertEqual(list(bank.sources(r)), list(scan(4, fs, [r])))

    def test_family(self):
        family.check()
        family.lineage()


class Study(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fit = train((0, 'unit-fit'))
        cls.test = assess((export(cls.fit), 'unit-test'))

    def test_unchanged_solver_and_assisted(self):
        tasks = [(6, r, s, 103+j, 512) for j, (r, s) in enumerate(transfer())]
        tasks.append((6, 214, 250, 695, 512))
        f = 4294967282
        values = evaluate([f], tasks)
        np.testing.assert_array_equal(values[0], original([EXPERT], tasks)[0])
        for j in (1, 10, 21, -1):
            self.assertEqual(values[f][j].tolist(), independent(tasks[j], f))
        self.assertEqual(int(values[f][-1, 0]), 0)

    def test_bounds(self):
        task = (6, 214, 250, 0, 512)
        for row in [(), (5, 214, 250, 0, 512), (6, 256, 3, 3, 512), (*task[:4], 511)]:
            with self.assertRaises(ValueError):
                solve([row])
        for bad in [[0]*24, [1 << 63]*25, [0]*24+[-1]]:
            with self.assertRaises(ValueError):
                solve([task], [bad])

    def test_intervention(self):
        m = self.fit['methods']
        cp = self.fit['checkpoint']
        self.assertEqual(digest(m['growing']), self.fit['restore'])
        self.assertEqual(set(m['growing']['active']) - set(m['blocked']['active']), {cp['victim']})
        self.assertEqual(m['frozen']['active'], cp['initial'])
        self.assertTrue(all(len(z['proposals']) == 160 for z in m.values()))
        self.assertEqual(len(m['blocked']['active']), 8)

    def test_deployment_boundary(self):
        changed = deepcopy(self.fit)
        changed['checkpoint']['direct'] = []
        changed['methods']['growing']['proposals'] = []
        self.assertEqual(export(self.fit), export(changed))
        self.assertNotIn('checkpoint', export(changed)[2])

    def test_reject_tampering(self):
        inspect((self.fit, self.test, 'unit-fit', 'unit-test'))
        tampered = deepcopy(self.test)
        tampered['outcomes']['main'][0][2].append([1, 0, 4])
        with self.assertRaises(ValueError):
            inspect((self.fit, tampered, 'unit-fit', 'unit-test'))
        fit = deepcopy(self.fit)
        fit['methods']['growing']['parent'] = -1
        with self.assertRaises(ValueError):
            inspect((fit, self.test, 'unit-fit', 'unit-test'))

    def test_decision_boundary(self):
        row = deepcopy(self.test)
        for group, n in [('main', 4), ('transfer', 3)]:
            row['outcomes'][group] = [[0, {'hit': 15}, []], [1, {'hit': 15+n}, []],
                                      [2, {'hit': 14+n}, []]]
        for a in ARMS:
            row['methods'][a].update(best=1 if a == 'growing' else 2, accepted=True, new=True)
        self.assertTrue(summary([scores(row)]*8)['advance'])
        row['outcomes']['transfer'][1][1]['hit'] -= 1
        result = summary([scores(row)]*8)
        self.assertTrue(result['primary_pass'])
        self.assertFalse(result['advance'])
        row['methods']['growing']['accepted'] = False
        self.assertFalse(scores(row)['main']['growing']['useful'])

    def test_source_lock(self):
        self.assertEqual(sources(), load(HERE/'results/lock.json'))
