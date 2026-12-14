"""Unit checks and cross-checks for the closed-loop feasibility pilot."""
from collections import Counter
from copy import deepcopy
from itertools import product
from math import isqrt
import unittest

from .audit import P, canonical_field, check_row, identity, kernel, reject, symbols
from .bound import closure, shortcut
from .fields import (GROUPS, OUT, UNITS, decode, digest, encode, generate, layout,
                     make, monomials, read, signature)
from .gate import better, ceiling, sizes
from .language import Registry, signatures, universe
from .panel import METHODS, cost, restrict, score
from .run import read_data, validate
from .solver import inputs, peel, quotient, solve


class FieldTests(unittest.TestCase):
    def test_template_disjointness(self):
        self.assertEqual(layout()['templates'], 24)
        self.assertEqual(signature('100 020 111'), signature('200 010 111'))

    def test_no_assessment_generation(self):
        with self.assertRaises(ValueError):
            make('assessment', 0, 0, 'x')
        cases = generate('seed')
        self.assertEqual(Counter(c['group'] for c, _ in cases), dict.fromkeys(GROUPS, 40))
        self.assertEqual(sum(p is not None for _, p in cases), 160)

    def test_reject_malformed_poly(self):
        for p in ([[1, 0, 0, 0]], [[0, 1, -1, 2]], [[1, 0, 0, 1], [1, 0, 0, 1]]):
            with self.assertRaises(ValueError):
                decode(p)

    def test_quotient(self):
        for d, n in ((4, 34), (5, 55), (6, 83)):
            self.assertEqual(len(monomials(d)), n)
            terms = quotient(d, {UNITS[0]: 1, UNITS[1]: -3})
            self.assertEqual(len(terms), n-d)
            self.assertTrue(all(y or z for x, y, z in terms))
        with self.assertRaises(ValueError):
            quotient(3, {UNITS[2]: 1})

    def test_bad_premise(self):
        case, _ = make('dev3', 3, 1, 'test')
        case['known'] = [[1, 0, 0, 1]]
        with self.assertRaises(ValueError):
            inputs(case)

    def test_scale_and_permutation(self):
        one = [{(1,): 1, (1, 1): 2}, {(2,): 1}, {(0,): 1}]
        # Two coordinate permutations and a time scaling.
        other = [{(1,): 7}, {(2,): 7}, {(0,): 7, (0, 0): 14}]
        self.assertEqual(canonical_field(one), canonical_field(other))
        scaled = [{(1,): 2, (1, 1): 8}, {(2,): 1}, {(0,): 1}]
        self.assertEqual(canonical_field(one), canonical_field(scaled))


class ExactTests(unittest.TestCase):
    def test_forced_zero_cascade(self):
        self.assertEqual(peel([{0: 1, 1: 2}, {1: 5, 2: 9}, {2: 2}])[0], [])
        self.assertEqual(peel([{0: 1}, {0: -7}])[0], [0, 1])

    def test_rotation_integral(self):
        field = [{UNITS[1]: 1}, {UNITS[0]: -1}, {UNITS[2]: 1}]
        for method in METHODS:
            r = solve(field, monomials(2), method)
            self.assertEqual(r['answer'], [[0, 2, 0, 1], [2, 0, 0, 1]])
            self.assertFalse(solve(field, monomials(1), method)['answer'])

    def test_no_recycled_known_powers(self):
        field = [{}, {UNITS[1]: 1}, {UNITS[2]: 1}]
        for method in METHODS:
            self.assertTrue(solve(field, monomials(4), method)['answer'])
            self.assertFalse(solve(field, quotient(4, {UNITS[0]: 1}), method)['answer'])

    def test_degeneracy(self):
        for method in METHODS:
            self.assertFalse(solve([{}, {}, {}], (), method)['answer'])
            self.assertTrue(solve([{}, {}, {}], (UNITS[0],), method)['answer'])

    def test_modulus_prime(self):
        self.assertTrue(all(P % d for d in range(2, isqrt(P)+1)))

    def test_modular_obstruction(self):
        field = [{(1,): 1}, {(0,): -1}, {(2,): 1}]
        n, basis = kernel(field, [(0, 0), (1, 1), (2,)])
        self.assertEqual(n, 1)
        self.assertTrue(reject(n, basis, 5))
        self.assertFalse(reject(n, basis, 3))

    def test_false_witness(self):
        field = [{(1,): 1}, {(0,): -1}, {(2,): 1}]
        with self.assertRaises(ValueError):
            identity(field, [[2, 0, 0, 2], [0, 2, 0, 1]])

    def test_consistency(self):
        for g, kind in product(GROUPS, range(4)):
            case, hidden = make(g, kind, 2, 'smoke')
            field, terms = inputs(case)
            reference = [symbols(p) for p in case['field']]
            identity(reference, hidden)
            for method in METHODS:
                identity(reference, solve(field, terms, method)['answer'])


class LanguageTests(unittest.TestCase):
    def test_nested_restore_and_fresh_load(self):
        reg = Registry()
        p, q, r, s = reg.base[:4]
        a = reg.admit('or', (p, q))
        b = reg.admit('and', (a, r))
        c = reg.admit('or', (b, s))
        expanded = reg.expand(c, monomials(6), 6)
        self.assertEqual(expanded[1], 7)
        saved = reg.withdraw(a)
        self.assertEqual([k for k, _ in saved], [a, b, c])
        with self.assertRaises(ValueError):
            reg.expand(c, monomials(6), 6)
        for dest in (reg, Registry()):
            dest.reload(saved)
            self.assertEqual(dest.expand(c, monomials(6), 6), expanded)

    def test_bad_proof(self):
        reg = Registry()
        key = reg.admit('or', reg.base[:2])
        records = reg.withdraw(key)
        records[0][1]['rule'] = 'and'
        with self.assertRaises(ValueError):
            reg.reload(records)
        with self.assertRaises(ValueError):
            reg.admit('or', ('missing', reg.base[0]))

    def test_universe_and_projection(self):
        reg = universe()
        keys = signatures(reg)
        self.assertEqual(len(keys), 5586)
        self.assertEqual(len(sizes(keys)), 380)
        for d in (4, 5, 6):
            terms = quotient(d, {UNITS[0]: 1})
            for k in list(keys)[::173]:
                sig, n = keys[k]
                self.assertEqual(reg.expand(k, terms, d), (restrict(d, True, sig[d-4]), n))

    def test_closure(self):
        for d, n in zip((4, 5, 6), (98, 334, 662)):
            costs, proofs = closure(d)
            self.assertEqual(len(costs), n)
            self.assertTrue(all(c % 2 for c in costs.values()))
            self.assertEqual(costs.keys(), proofs.keys())

    def test_five_percent_and_budget(self):
        base = dict(work=100, solves=4)
        self.assertTrue(better(dict(work=95, solves=4), base))
        self.assertFalse(better(dict(work=96, solves=4), base))
        self.assertFalse(better(dict(work=75, solves=3), base))
        self.assertEqual(ceiling(10, 0, 4), 0)
        self.assertEqual(ceiling(10, 1, 4), 0.6)
        self.assertEqual(ceiling(10, 1, 12), 0)
        self.assertEqual(score([dict(n=4, exists=False)], [4])['solves'], 0)


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_data(OUT)
        cls.report = read(OUT/'summary.json')

    def test_binding(self):
        self.assertEqual(validate(OUT), self.report['draw']['lock'])
        self.assertEqual(digest(self.rows), self.report['evidence'])
        self.assertEqual(digest(self.report), read(OUT/'audit.json')['summary'])
        self.assertEqual(digest(self.report), read(OUT/'bound.json')['summary'])

    def test_tampered_evidence(self):
        row = deepcopy(self.rows['dev2'][0])
        row['full']['sparse']['answer'] = []
        with self.assertRaises(ValueError):
            check_row(row, Counter())

    def test_quadratic_shortcut(self):
        seed = self.report['draw']['public_seed']
        n = sum(shortcut(r, seed) for rows in self.rows.values() for r in rows)
        self.assertEqual(n, 50)

    def test_fallback_charge(self):
        row = self.rows['dev1'][0]
        key = '0'
        self.assertEqual(cost(row, [0]*3, 3), 3*row['n']+row['probes'][key]['work']+
                         row['full']['peel']['work'])


if __name__ == '__main__':
    unittest.main()
