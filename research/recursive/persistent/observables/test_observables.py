"""Check the trusted boundary, exact transfer, repeated admission and negative cases."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ..language.study import read
from ..library import digest, encode
from .audit import point_test
from .checker import decode, verify_solution, verify_view
from .core import Coordinates, Exhausted, Meter, action, add, monomials, mul, pack, system, term
from .discover import extend, induce, solve
from .engine import Journal, Library, audit_solution, experiment, learn
from .run import solve as from_file
from .stress import physical
from .study import BUDGET, OUT, design
from .tasks import flows, matrices, tandem


def large():
    return Meter(10**7)


class KernelTests(unittest.TestCase):
    def test_discrete_is_not_a_derivative(self):
        p = {(0, 0): 1}
        reflection = system(1, [('map', [{(0,): -1}])])
        verify_solution(reflection, pack(p), large())
        reflection['actions'][0][0] = 'flow'
        with self.assertRaises(ValueError):
            verify_solution(reflection, pack(p), large())

    def test_product_rule(self):
        f = {(0, 0, 1): 3}
        self.assertEqual(action('flow', [term(1), term(0)], f, large()),
                         {(0, 1, 1): 6, (0, 0, 0): 3})
        rotation = system(2, [('flow', [term(1), {(0,): -1}])])
        energy = pack({(0, 0): 1, (1, 1): 1})
        verify_solution(rotation, energy, large())
        point_test(rotation, energy, 'diagnostic')

    def test_reject_invalid_proofs(self):
        for p in ([[[0], 1], [[0], -1]], [[[0], True]], [[[2], 1]], [[[-1], 1]],
                  [[[0], 0]], [[[1, 0], 1]], [[[0]*5, 1]]):
            with self.assertRaises(ValueError):
                decode(p, 2, 4, large())

    def test_no_trivial_answers(self):
        problem = system(2, [('flow', [term(0), term(1)])])
        for p in ([], [[[], 42]], [[[0, 1], 2]]):
            with self.assertRaises(ValueError):
                verify_solution(problem, p, large())
        self.assertIsNone(solve(problem, [1, 1], 4, large()))

    def test_dependent_coordinates(self):
        problem = system(3, [('map', list(map(term, range(3))))])
        view = dict(features=[pack(term(0)), pack({(0, 0): 1})],
                    reduced=system(2, [('map', [term(0), term(1)])]))
        with self.assertRaises(ValueError):
            verify_view(problem, view, large())

    def test_false_operation(self):
        problem = system(2, [('map', [term(1), term(0)])])
        features = [add(term(0), term(1))]
        out, missing = induce(problem, features, large())
        self.assertFalse(missing)
        view = dict(features=list(map(pack, features)), reduced=out)
        verify_view(problem, view, large())
        view['reduced']['actions'][0][1][0] = []
        with self.assertRaises(ValueError):
            verify_view(problem, view, large())

    def test_exponent_safety(self):
        problem = system(1, [('map', [{(0,)*13: 1}])])
        with self.assertRaises(ValueError):
            verify_solution(problem, [[[0], 1]], large())

    def test_nonclosed_features(self):
        swap = system(2, [('map', [term(1), term(0)])])
        self.assertIsNone(induce(swap, [term(0)], large())[0])

    def test_span_membership_and_residual(self):
        x = add(term(0), term(1))
        z = mul(x, x, large())
        for v in (term(2), term(0)):
            span = Coordinates([x], large())
            self.assertEqual(span.express(z), ({(0, 0): 1}, {}))
            self.assertTrue(span.express(v)[1])

    def test_full_weighted_basis(self):
        self.assertEqual(set(monomials([1, 2], 4)), {(0,), (1,), (0, 0), (0, 1), (0, 0, 0),
                                                       (1, 1), (0, 0, 1), (0, 0, 0, 0)})

    def test_expense_limits(self):
        meter = Meter(3)
        with self.assertRaises(Exhausted):
            meter.pay(4)
        self.assertEqual(sum(meter.partial.values()), 3)
        r = experiment(matrices('a', 4), matrices('a', 4, 1), 'full', 42)
        self.assertEqual((r['status'], r['work']), ('budget', 42))
        self.assertNotIn('solution', r)


class ReentryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = OUT/'example'
        cls.problem = read(folder/'calibration.json')
        cls.question = read(folder/'question.json')
        cls.archive = read(folder/'library.json')
        cls.answer = read(folder/'solution.json')

    def test_repeated_frozen_operator(self):
        before = extend(self.problem, large())
        after = extend(before['reduced'], large())
        self.assertEqual(after['reduced'], self.archive['links'][1]['reduced'])
        self.assertEqual(before['reduced']['arity'], 12)
        self.assertEqual(after['reduced']['arity'], 6)

    def test_transfer_in_fresh_solver(self):
        self.assertNotEqual(self.question, self.problem)
        package = from_file(self.archive, self.question, BUDGET)
        self.assertEqual(package, self.answer)
        self.assertTrue(audit_solution(self.question, package, large()))
        terminal = Library.load(package['archive'], large()).objects[-1]
        self.assertEqual(terminal['arity'], 1)
        verify_solution(terminal, pack(term(0)), large())

    def test_rehashed_archive_fails(self):
        broken = deepcopy(self.archive)
        broken['links'][-1]['reduced']['actions'][0][1][0] = [[[], 3]]
        broken['head'] = digest(broken['links'][-1])
        with self.assertRaises(ValueError):
            Library.load(broken, large())

    def test_missing_dependency(self):
        broken = deepcopy(self.archive)
        broken['links'].pop(0)
        with self.assertRaises(ValueError):
            Library.load(broken, large())

    def test_wrong_lift(self):
        broken = deepcopy(self.answer)
        broken['integrals'][1][0][1] += 7
        with self.assertRaises(ValueError):
            audit_solution(self.question, broken, large())

    def test_incompatible_action_rejected(self):
        wrong = deepcopy(self.question)
        wrong['actions'][0][1][0] = [[[], 19]]
        self.assertIsNone(Library.load(self.archive, large()).transfer(wrong, large()))

    def test_resume_and_reject_corrupt_log(self):
        with TemporaryDirectory() as d:
            path = Path(d)/'run'
            job = Journal.start(path, self.problem)
            self.assertTrue(job.step(BUDGET))
            next_job = Journal(path)
            self.assertTrue(next_job.step(BUDGET))
            self.assertEqual(Journal(path).lib.export(), self.archive)
            with self.assertRaises(OSError):
                job.step(BUDGET)
            file = path/'00000002.json'
            doc = read(file)
            doc['body']['data']['work'] -= 1
            doc['hash'] = digest(doc['body'])
            file.write_bytes(encode(doc))
            with self.assertRaises(ValueError):
                Journal(path)

    def test_all_raw_controls_can_succeed(self):
        small = system(2, [('flow', [term(1), {(0,): -1}])])
        for mode in ('raw', 'peel', 'ordered'):
            self.assertEqual(experiment(small, small, mode, 10000)['status'], 'proved')

    def test_no_domain_dispatch_for_oscillator(self):
        for kind in ('map', 'flow'):
            problem = physical(kind, 4)
            report = experiment(problem, problem, 'cold', BUDGET)
            self.assertEqual(report['status'], 'proved')
            self.assertEqual(report['solution']['archive']['links'][0]['reduced']['arity'], 3)

    def test_random_permutations(self):
        for fn, dims in [(flows, [2]), (matrices, [6]), (tandem, [12, 6])]:
            for root in ('z0', 'z1', 'z2'):
                obj = learn(fn(root, 4), 'full', large())
                self.assertEqual([p['arity'] for p in obj.objects[1:]], dims)

    def test_unmodified_sources(self):
        self.assertEqual(design(), read(OUT/'lock.json'))
