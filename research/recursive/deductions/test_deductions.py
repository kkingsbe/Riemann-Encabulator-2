"""Regression, negative and mechanism tests for the public pilot."""
from collections import Counter
from fractions import Fraction
from itertools import product
import unittest

from ..integrals.fields import GROUPS, RESERVE, SUPPORTS, signature
from .algebra import ATOMS, System, cancel
from .audit import check, step
from .bank import OUT, TEMPLATES, certify, digest, instance, layout
from .bound import best_unbounded, closure, contract
from .gate import better, discovery, statistics
from .language import Registry, build, enabled, extensions
from .ledger import evaluate, inputs, measure
from .run import evidence, read, validate


def toy(n, rows):
    s = object.__new__(System)
    s.field, s.terms = [], list(range(n))
    s.rows = dict(enumerate(rows))
    s.cols = {j: {i for i, a in s.rows.items() if j in a} for j in range(n)}
    s.lift, s.cost = [], 0
    return s


class Equations(unittest.TestCase):
    def test_cancel_exact_and_zero(self):
        a = {1: 4, 3: 2}
        self.assertEqual(cancel(a, {1: -6, 2: -3}, 1)[0], {2: 1, 3: -1})
        self.assertEqual(cancel(a, a, 3)[0], {})
        self.assertEqual(a[1], 4)

    def test_signed_ratios(self):
        rows = [{0: 1, 1: -2}, {1: 1, 2: 3}]
        projection, rest, stats = contract(rows, 3)
        self.assertEqual(projection, [(0, 1), (0, Fraction(1, 2)), (0, Fraction(-1, 6))])
        self.assertEqual((stats['free'], rest), (1, []))
        s = toy(3, rows)
        self.assertEqual(len(s.sweep('R')[0]), 2)
        self.assertEqual(len(s.cols), 1)

    def test_conflicting_cycle(self):
        rows = [{0: 1, 1: -2}, {1: 1, 2: -3}, {0: 1, 2: -5}]
        s = toy(3, rows)
        s.sweep('R')
        self.assertEqual(len(s.cols), 1)
        s.sweep('Z')
        self.assertFalse(s.cols)
        projection, _, stats = contract(rows, 3)
        self.assertEqual(projection, [None]*3)
        self.assertEqual(stats['contradictions'], 1)

    def test_new_short_rows(self):
        rows = [{0: 1, 1: -1}, {0: 2, 1: -2, 2: 1}, {2: 2, 3: 1}]
        proj, rest, info = contract(rows, 5)
        self.assertEqual((info['waves'], rest), (2, []))
        self.assertEqual(proj, [(0, 1), (0, 1), None, None, (4, 1)])

    def test_real_residual(self):
        rows = [{0: 2, 1: 1, 2: 3}]
        s = toy(3, rows)
        self.assertFalse(s.sweep('S')[0])
        self.assertEqual(contract(rows, 3)[1], rows)
        child = s.clone()
        self.assertEqual(len(child.sweep('T')[0]), 1)
        self.assertFalse(child.rows)
        self.assertEqual(len(s.sweep('L')[0]), 1)

    def test_duplicate_support(self):
        s = toy(2, [{0: 1, 1: 1}, {0: 1, 1: -1}, {0: -2, 1: -2}])
        self.assertEqual(s.sweep('D')[0], [[1, 0], [2, 0]])
        self.assertEqual(s.cols, {0: {0}, 1: {0, 1}})
        s.sweep('S')
        self.assertFalse(s.cols)

    def test_short_rules_agree_in_every_small_system(self):
        rows = [{i: v for i, v in enumerate(x) if v}
                for x in product((-1, 0, 1), repeat=3) if any(x)]
        for a, b in product(rows, repeat=2):
            s = toy(3, [a, b])
            s.sweep('S')
            _, rest, info = contract([b, a], 3)
            self.assertEqual((len(s.cols), len(s.rows)), (info['free'], len(rest)))

    def test_bad_tapes(self):
        for op, tape in [('Z', [[0, 0]]), ('D', [[0, 0]]), ('L', [[0, 2]]), ('R', [])]:
            with self.assertRaises(ValueError):
                step({0: {0: 2, 1: -1}}, {0, 1}, op, tape, Counter())


class Language(unittest.TestCase):
    def test_guard_boundary(self):
        self.assertFalse(enabled('>', 4, 8))
        self.assertTrue(enabled('<', 4, 8))
        self.assertFalse(enabled('*', 0, 8))
        with self.assertRaises(ValueError):
            enabled('?', 1, 3)

    def test_enumerator(self):
        reg, levels = build()
        self.assertEqual(list(map(len, levels)), [6, 90, 1350, 20250])
        self.assertEqual(len(reg.records), 21696)
        self.assertEqual(len(extensions('S*Z')), 15)

    def test_reject_unproved_instructions(self):
        r = Registry()
        for op, parents in [('X', []), ('*', [r.names['S']]*2), ('>', ['bad', 'bad'])]:
            with self.assertRaises(ValueError):
                r.admit(op, parents)
        r.records[r.names['Z']]['rule'] = 'S'
        with self.assertRaises(ValueError):
            r.expand(r.names['Z'])

    def test_qualifying_threshold(self):
        ref = dict(hits=2, work=100)
        self.assertTrue(better(dict(hits=2, work=95), ref))
        self.assertFalse(better(dict(hits=1, work=90), ref))
        self.assertFalse(better(dict(hits=2, work=96), ref))

    def test_inert_extension(self):
        effects = dict(dev1={'Z': b'x', 'Z*D': b'x', 'Z*S': b'y'})
        possible, good, stats = discovery([['Z'], ['Z*D', 'Z*S']], effects,
                                           dict(dev1={'Z*D', 'Z*S'}), 1)
        self.assertEqual(possible, good)
        self.assertEqual(good, {'Z*S'})
        self.assertEqual(stats['maximum_gain_over_uniform'], 0)

    def test_budget_negatives(self):
        rows = [dict(positive=p, states={'': dict(dim=3)}) for p in (True, False)]
        self.assertEqual(statistics(rows, [18, 1]), dict(work=19, hits=1, budgets=[0, 1, 1]))


class Pilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = evidence(OUT)['groups']
        cls.first = cls.groups['dev1'][0]
        cls.summary = read(OUT/'summary.json')

    def test_separation(self):
        old = {signature(s) for row in (*SUPPORTS, RESERVE) for s in row}
        fresh = {signature(s) for row in TEMPLATES for s in row}
        self.assertFalse(fresh & old)
        self.assertEqual(len(fresh), 20)
        self.assertEqual(layout(), read(OUT/'lock.json')['bank'])
        with self.assertRaises(ValueError):
            instance('test', 'assessment', 0, 0, 0)

    def test_positive_and_absence(self):
        for entry in self.groups['dev1'][:10]:
            self.assertIsNone(certify(entry['case'], entry['planted']))
            self.assertEqual(closure(entry)['free'], int(bool(entry['planted'])))
        self.assertEqual(certify(self.first['case'], None), 'unexpected_nullity')

    def test_real_polynomial(self):
        answer = [[0, 0, 2, 4], [0, 3, 0, 2], [1, 1, 1, 1], [4, 0, 0, -1]]
        node = System(*inputs(self.first['case']))
        node.sweep('Z')
        self.assertEqual(len(node.cols), 4)
        node.sweep('R')
        self.assertEqual(node.finish()[0], answer)
        self.assertEqual(len(node.cols), 1)

    def test_verify_forgery(self):
        entry = dict(self.first, ledger=measure(self.first['case']))
        entry['ledger']['states']['Z']['answer'][0][-1] += 1
        with self.assertRaises(ValueError):
            check(entry, Counter())

    def test_ledger_execution_and_restore(self):
        chain = ['Z>S', 'Z>S*D', 'Z>S*D*T']
        r = Registry()
        for code in chain:
            r.admit(code[-2], [r.names[code[:-2]], r.names[code[-1]]])
        a, b, c = [r.names[code] for code in chain]
        archive = [[key, r.records[key]] for key in (a, b, c)]
        for cut in (a, b):
            fresh = Registry()
            fresh.load(archive)
            removed = fresh.withdraw(cut)
            self.assertEqual(a in fresh.records, cut == b)
            with self.assertRaises(ValueError):
                fresh.expand(c)
            fresh.load(removed)
            self.assertEqual(fresh.records, r.records)
            for g in GROUPS:
                for entry in self.groups[g][:10:9]:
                    node = System(*inputs(entry['case']))
                    self.assertEqual(fresh.apply(c, node), evaluate(entry['ledger'], chain[-1]))
                    self.assertFalse(node.lift)
        with self.assertRaises(ValueError):
            Registry().load(archive[1:])
        with self.assertRaises(ValueError):
            Registry().load([[a, r.records[b]]])

    def test_limited_and_unlimited_oracle(self):
        panel = self.groups['check3']
        costs = [best_unbounded(e)['work'] for e in panel]
        for entry, price in zip(panel, costs):
            row = entry['ledger']
            self.assertEqual(price, min(evaluate(row, 'S')['work'], row['full']['peel']['work']))
        self.assertEqual(sum(costs), self.summary['panels']['check3']['oracle']['work'])

    def test_stop_and_bindings(self):
        self.assertEqual(validate(OUT), self.summary['seed']['lock'])
        self.assertFalse(self.summary['proceed'])
        self.assertEqual(self.summary['chains']['ABC'], 1708)
        self.assertEqual(self.summary['chains']['joint'], 0)
        for name in ('audit', 'bound'):
            self.assertEqual(read(OUT/(name+'.json'))['summary'], digest(self.summary))
        self.assertFalse(read(OUT/'bound.json')['oracle']['recovers_a'])
