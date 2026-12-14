"""Regression tests for proof admission, partial execution, cost and discovery."""
from copy import deepcopy
from itertools import product
from random import Random
import unittest

from ..conjectures.domain import REPS, leaves, read
from ..conjectures.evidence import join
from ..conjectures.run import evidence
from ..depth.audit import native
from ..scaling.policy import digest
from .audit import bill, inspect
from .compiler import FIXED, derive, load, plan, prior, registry, search, training
from .cover import partition
from .domain import PANELS, TRAIN, rules, sample, select
from .engine import Pending, Trial, Verified, compose, essential, premise
from .reach import (OUT, PILOTS, TARGETS, check_closure, corridor, endpoints,
                    history, witness)
from .run import deploy, validate


class ProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.obj = read(OUT/'fit.json')
        cls.model = prior()
        cls.available = registry(cls.model)

    def test_binding(self):
        self.assertEqual(validate(OUT), self.obj['lock'])
        self.assertEqual(digest(self.obj), read(OUT/'seed.json')['fit'])

    def test_terminal_obligations_only(self):
        proof = derive(self.model)
        self.assertEqual(proof, self.obj['compiled']['proof'])
        self.assertEqual({'CDT', 'BCDT'}, {t for t in proof['tokens'] if t.endswith('T')})
        self.assertEqual(len(proof['tokens']['BCW']), 13)
        self.assertEqual(len(proof['tokens']['CDW']), 17)
        self.assertEqual(sum(x['child'] == 'BC' for x in proof['derivation']), 2)

    def test_tampered_derivation(self):
        op = deepcopy(self.obj['compiled'])
        op['proof']['derivation'][0]['steps']['coverage'] = 'assumed'
        with self.assertRaises(ValueError):
            load(op, self.available, self.model, 'direct')

    def test_unsupported_bytecode(self):
        op = deepcopy(self.obj['compiled'])
        for order in (['ABT'], ['ABE', 'ABE'], ['accept'], ['BCT']):
            op['plan']['order'] = order
            with self.assertRaises(ValueError):
                load(op, self.available, self.model, 'direct')

    def test_modified_masks(self):
        op = deepcopy(self.obj['compiled'])
        op['plan'] = dict(order=['ABW'], masks={'ABW': [64]})
        with self.assertRaises(ValueError):
            load(op, self.available, self.model, 'direct')

    def test_removal_and_restoration(self):
        before = deploy('compiled', self.obj)
        self.assertEqual(before, deploy('restored', self.obj))
        self.assertEqual(deploy('removed', self.obj), deploy(self.obj['fallback'], self.obj))
        self.assertNotEqual(before, deploy('removed', self.obj))
        with self.assertRaises(ValueError):
            load(self.obj['compiled'], {'8H-B': 'wrong'}, self.model, 'direct')


class ExecutionTests(unittest.TestCase):
    def test_pending_prefix(self):
        for path in PILOTS:
            trial = Trial(path)
            self.assertTrue(trial.test('ABE', []))
            self.assertFalse(trial.test('ABT', []))
            item = trial.bank['AB']
            self.assertIsInstance(item, Pending)
            self.assertIn('T', item.owed)
            self.assertNotIn('E', item.owed)
            self.assertNotIsInstance(item, Verified)
            code, result = trial.finish()
            self.assertEqual(code, 0)
            self.assertIsInstance(result, Verified)
            self.assertEqual(result.fingerprint, inspect(path)[2])

    def test_not_a_final_constructor(self):
        with self.assertRaises(ValueError):
            Trial(PILOTS[0]).build('ABCD')

    def test_bad_alignment_and_classes(self):
        for path in ((-1, 105, 78, 69), (321, 78, 105, 69), (105, 78, 105, 78),
                     (True, 105, 78, 69), PILOTS[0][:-1]):
            with self.assertRaises(ValueError):
                rules(path)

    def test_bad_partial_width(self):
        with self.assertRaises(ValueError):
            compose(bytes(31), bytes(8))

    def test_native_and_scalar_cost(self):
        paths = sample('transfer15', 'unit')[:16] + list(PILOTS)
        masks = derive(prior())['tokens']
        for path in paths:
            row = inspect(path)
            for order in list(FIXED.values()) + [['BCW', 'CDW', 'ABW']]:
                program = plan(order, masks)
                self.assertEqual(Trial(path).apply(program), bill(row, program))

    def test_early_rejection(self):
        path = PILOTS[0]
        # A deliberately unsound empirical test would reject this verified result.
        self.assertEqual(Trial(path).apply(plan(['ABT'], {})), ['ABT', 5*128, None])

    def test_positive_loss_precedes_cost(self):
        x = search(training([PILOTS[0]]), {'ABT': []})
        self.assertEqual(x['missed'], 0)
        self.assertEqual(x['plan']['order'], [])

    def test_random_endpoint_oracle(self):
        rng = Random(9)
        for p, q in product(range(2, 6), repeat=2):
            for _ in range(10):
                a = bytes(rng.randrange(2) for _ in range(1 << p))
                b = bytes(rng.randrange(2) for _ in range(1 << q))
                self.assertEqual(endpoints(a, b), essential(compose(a, b)))

    def test_leaf_order(self):
        for i, j in ((321, 105), (105, 78), (78, 69)):
            _, h = join(native(), premise(i), premise(j), leaves()[i][2], leaves()[j][3])
            self.assertEqual(compose(premise(i), premise(j)), h)


class DiscoveryTests(unittest.TestCase):
    def test_selection_matches_flattening(self):
        blocks = [([0, 1], [2], [3, 4], [5, 6]), ([2], [0, 1], [3], [4])]
        flat = [p for b in blocks for p in product(*b)]
        self.assertEqual(list(select(blocks, [0, 6, 8, 9])), [flat[i] for i in (0, 6, 8, 9)])
        with self.assertRaises(ValueError):
            list(select(blocks, [10]))

    def test_proper_holdout(self):
        for name in PANELS:
            if name == 'development':
                continue
            paths = sample(name, 'test')
            self.assertTrue(all(leaves()[p[0]][0] == 6 for p in paths))
            self.assertTrue(all(REPS[rules(p)[0]] not in TRAIN for p in paths))
            self.assertFalse(set(paths).intersection(PILOTS))

    def test_reachability(self):
        report = read(OUT/'reach.json')
        self.assertEqual(len(corridor()[1]), 176)
        self.assertEqual([witness(path) for path in PILOTS], report['witnesses'])
        self.assertFalse(history()[1] & TARGETS)

    def test_incomplete_closure(self):
        data = evidence(OUT/'closure.json.gz')
        data['waves'][0].pop()
        with self.assertRaisesRegex(ValueError, 'missing pairs'):
            check_closure([leaves()[i] for i in corridor()[1]], data)

    def test_cover_demands_disjointness(self):
        self.assertEqual(len(partition({1: {1, 2, 3}, 2: {3, 1, 2}, 3: {4, 5, 6}})), 2)
        with self.assertRaises(ValueError):
            partition({1: {1, 2, 3}, 2: {3, 4, 5}})

    def test_cascade_accounting(self):
        report = read(OUT/'cascade.json')
        self.assertEqual(report['successes'], sum(row[3] for row in report['widths']))
        self.assertEqual(report['population'], sum(row[2] for row in report['widths']))
        cover = read(OUT/'cover.json')
        self.assertEqual(cover['recovered'], sum(row[4] for row in report['widths']))
        self.assertEqual(cover['minimum'], len(cover['groups']))


if __name__ == '__main__':
    unittest.main()
