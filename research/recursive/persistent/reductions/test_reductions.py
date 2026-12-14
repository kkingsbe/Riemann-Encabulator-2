"""Adversarial proof checks, synthesis, replay, deployment and persistence."""
from collections import Counter
from copy import deepcopy
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import json
import unittest

from ..library import digest
from ...loop3.domain import SPEC, deploy
from .audit import identify
from .checker import SOURCE, INPUT, certify, verify_use
from .engine import ReductionEngine, load, settings
from .environment import HERE, historical, old_supports, position
from .miner import discover
from .rules import Rulebook, apply
from .run import derive
from .solver import LEGACY, POLICY, solve
from .study import OUT, design, read
from .synthesis import canonical, synthesize


class Algebra(unittest.TestCase):
    def setUp(self):
        self.book = Rulebook()
        self.first = synthesize((3,), [SOURCE, SOURCE])
        self.key = digest(self.first)
        self.book.admit(self.key, self.first)
        self.body = synthesize((3, 7), [self.key, SOURCE])

    def test_infer_polynomial(self):
        self.assertEqual(self.body['weights'], [[[1, 1, 2]], [[-1, 0, 2]],
                                                [[1, 0, 1], [-1, 1, 0]]])
        self.assertEqual(certify(self.body, self.book.records), 4)
        self.assertEqual(identify(self.body), 1)

    def test_rule_is_not_an_example_lookup(self):
        for a, b, c in permutations([2, 3, 5]):
            eq = [{0: a, 1: 7, 2: 1}, {0: b, 1: 1, 3: 1}, {1: c, 4: 1}]
            result, coeff = apply(self.body, eq, (0, 1, 2), (0, 1), Counter())
            self.assertEqual(coeff, [b*c, -a*c, a-7*b])
            self.assertEqual(set(result), {2, 3, 4})

    def test_guard_and_degenerate(self):
        # All pivot cells present, contrary to the proposed guard.
        rows = [{0: 1, 1: 1}, {0: 1, 1: 2}, {0: 3, 1: 4}]
        self.assertIsNone(apply(self.body, rows, range(3), range(2), Counter()))
        rows = [{0: 1, 1: 2}, {0: 2, 1: 4}, {1: 3}]
        self.assertIsNone(apply(self.body, rows, range(3), range(2), Counter()))

    def test_reject_nonidentity_even_with_correct_hash(self):
        self.body['weights'][0][0][0] *= -1
        with self.assertRaisesRegex(ValueError, 'polynomial identity'):
            self.book.admit(digest(self.body), self.body)

    def test_reject_vacuous_proofs(self):
        for value in ([], [[0, 1, 2]], [[True, 1, 2]], [[1, 0, 2]], [[1, 1, 2], [-1, 1, 2]]):
            bad = deepcopy(self.body)
            bad['weights'][0] = value
            with self.assertRaises(ValueError):
                certify(bad, self.book.records)

    def test_malformed_binding(self):
        with self.assertRaises(ValueError):
            apply(self.body, [], (0, 0, 1), (0, 1), Counter())

    def test_forged_concrete_result(self):
        rows = [{0: 1, 2: 1}, {0: 1, 3: 1}]
        with self.assertRaises(ValueError):
            verify_use(self.first, rows, (0,), [1, -1], {2: 1})
        with self.assertRaises(ValueError):
            verify_use(self.first, rows, (0,), [2, -2], {2: 2, 3: -2})

    def test_singular_shapes_do_not_compile(self):
        self.assertIsNone(synthesize((3, 3), [self.key, self.key]))
        self.assertIsNone(synthesize((3,)*5, [self.key, self.key]))

    def test_canonical_under_relabelling(self):
        self.assertEqual(canonical((6, 7))[0], canonical((7, 3))[0])
        self.assertEqual(canonical((3, 15, 7))[0], canonical((13, 9, 15))[0])

    def test_provenance_required(self):
        child = digest(self.body)
        with self.assertRaises(ValueError):
            Rulebook.load([[child, self.body]])
        self.book.admit(child, self.body)
        saved = self.book.export()
        self.assertEqual(self.book.withdraw(self.key), [self.key, child])
        self.assertEqual(Rulebook.load(saved).export(), saved)
        self.assertEqual(self.book.records, {SOURCE: INPUT})

    def test_requires_independent_supports(self):
        rows = {0: {0: 1, 1: 2, 2: 3}, 1: {0: 2, 1: 1, 2: 4}}
        lib = Rulebook()
        one = discover([('a/0', rows), ('a/1', rows)], lib)
        two = discover([('a/0', rows), ('b/0', rows)], lib)
        self.assertFalse(one['admitted'])
        self.assertEqual(two['admitted'][0]['key'], self.key)
        self.assertEqual(lib.records, {SOURCE: INPUT})


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = read(OUT/'operations.json')
        cls.book = load(cls.archive)
        cls.summary = read(OUT/'summary.json')

    def test_archived_chain(self):
        self.assertEqual(read(OUT/'lock.json'), design())
        run = ReductionEngine(OUT/'journal')
        self.assertEqual(run.status(), self.summary['status'])
        self.assertEqual(run.export(), self.archive)
        self.assertEqual(len(historical()), 215)
        self.assertEqual(read(OUT/'audit.json')['summary'], digest(self.summary))

    def test_polynomial_uses_learned_rows(self):
        case = read(OUT/'case.json')
        rec = solve(case, self.book)
        self.assertEqual(rec, read(OUT/'solution.json'))
        self.assertGreater(len(rec['extra']), 0)
        self.assertEqual(bool(deploy(LEGACY, POLICY['root'], case)['answer']), bool(rec['answer']))
        self.assertFalse(solve(case, self.book, mode='none')['extra'])
        self.assertEqual(LEGACY.spec, SPEC)

    def test_example_from_validation(self):
        ex = read(HERE/'example.json')
        self.assertEqual(derive(self.book, ex), dict(applicable=True, multipliers=[-7, -1, 3],
                                                   equation=[0, 0, 0, 1]))
        ex['rows'][2][0] = 1
        self.assertEqual(derive(self.book, ex), dict(applicable=False))

    def test_tampered_export(self):
        with self.assertRaises(ValueError):
            load(dict(self.archive, policy='other'))
        changed = deepcopy(self.archive)
        changed['operations'][1][1]['weights'][0][0][0] *= -1
        with self.assertRaises(ValueError):
            load(changed)

    def test_audit_identifies_every_formula(self):
        for _, op in self.archive['operations']:
            self.assertIn(identify(op), (-1, 1))

    def test_new_supports(self):
        from ...loop3.bank import canonical, template
        seen = old_supports().copy()
        seed = self.summary['draw']['public']
        for i in range(1, 13):
            for j in range(4):
                key = canonical(template(seed, position(seed, i), j))
                self.assertNotIn(key, seen)
                seen.add(key)

    def test_removal_rebuilds_search(self):
        history = json.loads(gzip.decompress((OUT/'histories.json.gz').read_bytes()))
        for i, cut in enumerate(self.summary['cuts']):
            alternative = history[cut['arm']]
            self.assertEqual(alternative[i]['withdrawn'], cut['key'])
            self.assertNotEqual(history['learned'][i+1]['proposals'], alternative[i+1]['proposals'])
            self.assertTrue(cut['recovered'])

    def test_resume_and_restore(self):
        with TemporaryDirectory() as tmp:
            conf = settings('test-reduction-extension', keep=1, pair_limit=30)
            path = Path(tmp)/'live'
            run = ReductionEngine.start(path, conf)
            run.step()
            second = ReductionEngine(path, verify=True)
            second.step()
            self.assertEqual(second.status(), run_status(path))
            restored = second.fork(Path(tmp)/'restore')
            self.assertEqual(second.head, restored.head)
            with self.assertRaises(FileExistsError):
                run.step()


def run_status(path):
    return ReductionEngine(path, verify=True).status()
