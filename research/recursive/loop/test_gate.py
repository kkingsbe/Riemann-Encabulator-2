"""The generalized cost model must reproduce Study 8H-C exactly at four leaves."""
from itertools import permutations
import unittest

from ..conjectures.domain import read
from ..conjectures.run import evidence
from ..operations.compiler import FIXED, derive, prior, search
from ..operations.engine import CHILDREN, compose, premise
from .gate import (HERE, NAMES, Panel, adopt, analyse, bits, controls, cut, decide, intervals, laws,
                   measure, show, table, tokens)

STORED = HERE/'../operations/results'


def old(token):
    return show(token).replace('/', '')


class StructureTests(unittest.TestCase):
    def test_build_tree_matches_8hc(self):
        for part, (a, b) in CHILDREN.items():
            i, j = NAMES.index(part[0]), NAMES.index(part[-1])+1
            self.assertEqual(NAMES[i:cut(i, j)], a)
            self.assertEqual(NAMES[cut(i, j):j], b)
        self.assertEqual(cut(0, 5), 2)

    def test_controls_match_8hc(self):
        fixed = controls(4)
        self.assertEqual(list(map(old, fixed['nested'])), FIXED['nested'])
        self.assertEqual(list(map(old, fixed['outer'])), FIXED['fixed'])
        self.assertEqual(fixed['direct'], FIXED['direct'])

    def test_tokens_match_certified_derivation(self):
        mine = {old(t): list(m) for t, m in tokens(4, laws()).items()}
        self.assertEqual(mine, derive(prior())['tokens'])

    def test_coverage_only_on_suffixes(self):
        for n in (3, 4, 5, 6):
            found = {t[:2] for t in tokens(n, laws()) if t[2] == 'T'}
            self.assertEqual(found, {(i, n) for i in range(1, n-1)})
            self.assertEqual(len(intervals(n)), n*(n-1)//2-1)

    def test_bits(self):
        self.assertEqual(bits([True, False, True, True]), 0b1101)
        self.assertEqual(bits([]), 0)


class StoredEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = evidence(STORED/'development.json.gz')
        cls.fit = read(STORED/'fit.json')
        cls.rows = adopt(cls.data)
        cls.panel = Panel(cls.rows, laws())

    def order(self, names):
        return [(NAMES.index(s[0]), NAMES.index(s[-2])+1, s[-1]) for s in names]

    def test_compiled_plan_work(self):
        plan = self.fit['compiled']['plan']['order']
        total, live = self.panel.run(self.order(plan))
        self.assertEqual(total, self.fit['compiled']['work'])
        self.assertFalse(self.panel.good & ~live)
        self.assertEqual(self.panel.good.bit_count(), self.fit['compiled']['positives'])

    def test_every_fixed_plan_matches_old_search(self):
        proof = derive(prior())['tokens']
        for name, plan in FIXED.items():
            want = search(self.data, {t: proof[t] for t in plan}, {tuple(plan)})
            self.assertEqual(self.panel.work(self.order(plan)), want['work'], name)

    def test_evidence_bill(self):
        scoring = self.fit['compiled']['scoring']
        self.assertEqual(self.panel.evidence(), self.data['work']+scoring['feature_rows'])
        self.assertEqual(self.panel.evidence()+scoring['programs'],
                         self.fit['compiled']['development_cost'])

    def test_reference_reproduces_the_four_check_optimum(self):
        # The old search also forbade T and W on one interval. Neither optimum uses W.
        best = self.panel.best(cap=4)
        self.assertTrue(best['exhaustive'])
        self.assertEqual(best['work'], self.fit['compiled']['work'])

    def test_bounds_are_ordered(self):
        report = analyse(self.rows, laws(), cap=6)
        self.assertEqual(report['unsound'], [])
        self.assertLessEqual(report['bound'], report['reference']['work'])
        self.assertLessEqual(report['reference']['work'], min(report['fixed'].values()))
        self.assertLessEqual(report['greedy']['work'], report['fixed']['direct'])
        self.assertTrue(report['optimum']['exhaustive'])
        self.assertLessEqual(report['bound'], report['optimum']['work'])
        self.assertLessEqual(report['optimum']['work'], report['greedy']['work'])
        self.assertEqual(report['basis'], 'optimum')
        self.assertEqual(report['headroom'], report['over_conventional'])
        self.assertLess(report['headroom'], report['ceiling'])

    def test_measure_reproduces_stored_rows(self):
        picks = [r for r in self.rows if r[1] == 0][:3] + self.rows[:40:8]
        self.assertEqual(measure([r[0] for r in picks]), picks)

    def test_composition_is_associative(self):
        for a, b, c, d in [r[0] for r in self.rows[:200:20]]:
            left = compose(compose(premise(a), premise(b)), premise(c))
            self.assertEqual(left, compose(premise(a), compose(premise(b), premise(c))))
            self.assertEqual(table((a, b, c, d)), compose(left, premise(d)))


class SearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = adopt(evidence(STORED/'development.json.gz'))
        cls.rows = [r for r in rows if r[1] == 0] + rows[:3000:7]
        cls.panel = Panel(cls.rows, laws())

    def test_branch_and_bound_equals_brute_force(self):
        usable = list(self.panel.tokens)
        brute = min(self.panel.run(list(p))[0] for n in range(4)
                    for p in permutations(usable, n))
        self.assertEqual(self.panel.best(cap=3)['work'], brute)

    def test_bound_is_below_every_short_program(self):
        floor = self.panel.bound()
        for n in range(3):
            for p in permutations(self.panel.tokens, n):
                self.assertLessEqual(floor, self.panel.run(list(p))[0])

    def test_greedy_never_loses_to_direct(self):
        order, work = self.panel.greedy()
        self.assertEqual(work, self.panel.work(order))
        self.assertLessEqual(work, self.panel.work([]))


class DecisionTests(unittest.TestCase):
    def group(self, **changes):
        base = dict(leaves=5, completions=40, sources=[1, 2, 3, 4], unsound=[], headroom=0.2,
                    evidence=1000, fixed=dict(direct=900, nested=500), target=400)
        return dict(base, **changes)

    def test_each_condition_can_stop_the_study(self):
        good = self.group()
        self.assertTrue(decide({5: good}, {5: good})['proceed'])
        for bad in (self.group(completions=29), self.group(sources=[1, 2, 3]),
                    self.group(headroom=0.049), self.group(unsound=['AB/W']),
                    self.group(evidence=10**6)):
            self.assertFalse(decide({5: bad}, {5: good})['proceed'])
        flat = decide({5: good}, {5: self.group(target=500)})
        self.assertIsNone(flat['break_even_sweeps'])
        self.assertFalse(flat['amortization'])

    def test_three_leaf_headroom_is_not_required(self):
        small = self.group(leaves=3, headroom=0.0)
        self.assertTrue(decide({3: small, 5: self.group()}, {5: self.group()})['headroom'])


if __name__ == '__main__':
    unittest.main()
