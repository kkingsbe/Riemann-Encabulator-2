"""Contracts for query limits, failure conditioning, restored policies and bounds."""
from copy import deepcopy
from itertools import combinations, permutations
from random import Random
from unittest import TestCase

from ..codes.truth import verify
from ..routing.catalogue import apply
from ..routing.policy import bank
from ..scaling.policy import digest
from .audit import trace
from .bound import optimum
from .experiment import export, scores, summary, test as assess
from .permutation import DENOM, expectation
from .policy import ARMS, train
from .preflight import opportunity
from .proposals import HERE, bucket, evaluate, hit, menu
from .ranker import fit, masks, order, selector, tree
from .run import load, sources


class Policy(TestCase):
    def test_preflight(self):
        self.assertEqual(opportunity(), load(HERE/'preflight.json'))

    def test_open_loop_optimum(self):
        rng = Random(811)
        rows = [[rng.randrange(5) for _ in range(25)] for _ in range(60)]
        def score(triple):
            return sum(any(r[j] == 0 for j in triple) for r in rows)
        self.assertEqual(score(order(masks(rows))), max(map(score, combinations(range(25), 3))))

    def test_failure_not_future_answers(self):
        # A first try solves most cases. The two failure bands need different
        # rescue positions, with four distinct positions needed across both.
        rows = [[0]+[7]*24 for _ in range(30)]
        for j in range(1, 5):
            row = [1 if j < 3 else 45]+[7]*24
            row[j] = 0
            rows.extend([row]*6)
        model = tree(rows, masks(rows), 0)
        select = selector('adaptive', model, 6, (10, 2))
        self.assertNotEqual(select([(0, 1)]), select([(0, 45)]))
        for cost in (1, 4, 8, 16, 32):
            j = select([(0, cost)])
            for second in (1, 4, 8, 16, 32):
                self.assertEqual(len({0, j, select([(0, cost), (j, second)])}), 3)
        self.assertTrue(all(bucket(6, x) == bucket(7, 2*x) for x in range(1, 50)))
        with self.assertRaises(ValueError):
            bucket(6, 0)

    def test_query_boundary(self):
        calls = []
        def choose(observed):
            calls.append(len(observed))
            return len(observed)
        result = evaluate(6, (10, 2), 0, choose)
        self.assertEqual(calls, [0, 1, 2])
        self.assertTrue(verify(6, result[1], 10, 2))
        self.assertTrue(hit([0, 10, 509], [[], 0]))
        self.assertFalse(hit([0, 10, 510], [[], 0]))
        for j in (-1, 0, 25):
            with self.assertRaises(ValueError):
                evaluate(6, (10, 2), 0, lambda log: j)

    def test_diagnostic_changes_only_gates(self):
        for p in bank()[7][::17]:
            for v in (0, 4):
                plain, aligned = menu(7, p, v), menu(7, p, v, True)
                self.assertEqual([x for x in plain if len(x) == 2], [x for x in aligned if len(x) == 2])
                self.assertEqual(len(aligned), 25)
                for recipe in aligned:
                    self.assertLessEqual(apply(7, *p, recipe).bit_length(), 128)


class Evidence(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fit = train((0, 'cases'))
        cls.test = assess((export(cls.fit), 'assessment'))

    def test_tamper_rejected(self):
        r, t, _, outputs = self.test['panels']['6'][0]
        spec = self.fit['methods']['adaptive']['spec']
        trace(6, (r, t), 'adaptive', spec, outputs[0])
        for changed in (0, 1, 2):
            log = deepcopy(outputs[0])
            i, z = log[0][changed]
            log[0][changed] = (i, z+1)
            with self.assertRaises(ValueError):
                trace(6, (r, t), 'adaptive', spec, log)

    def test_intervention(self):
        fit = self.fit
        self.assertEqual(fit['restored'], digest(fit['methods']['adaptive']))
        self.assertEqual(fit['methods']['adaptive']['spec'][0], fit['methods']['masked']['spec'][0])
        for row in self.test['panels']['7']:
            for table in row[3:]:
                self.assertEqual(table[0][0][0], table[2][0][0])
        self.assertEqual(len(export(fit)), 3)
        clean = deepcopy(fit)
        clean['models'] = clean['guard'] = clean['census'] = None
        self.assertEqual(export(fit), export(clean))

    def test_rejected_tools(self):
        row = deepcopy(self.test)
        row['deployed'] = [False]*len(ARMS)
        stats = scores(row)
        self.assertTrue(all(stats['main'][a]['gain'] == 0 for a in ARMS))
        self.assertFalse(summary([stats]*4)['advance'])

    def test_transfer_veto(self):
        row = scores(self.test)
        for p, group in row.items():
            for a in ARMS:
                group[a].update(useful=a == 'adaptive', gain=int(a == 'adaptive'))
        self.assertTrue(summary([row]*4)['advance'])
        row['wide']['combined']['gain'] = 1
        self.assertFalse(summary([row]*4)['advance'])

    def test_finite_separation(self):
        cases = [[0, 1, 1, 1], [2, 0, 1, 1], [12, 1, 0, 1], [32, 1, 1, 0]]
        result = optimum(6, cases)
        self.assertEqual((result['fixed'], result['adaptive']), (3, 4))

    def test_random_gate_expectation(self):
        model = [1, [[2, [0]*5], [3, [2]*5], [0, [3]*5], [2, [3]*5], [3, [0]*5]]]
        select = selector('adaptive', model, 7, (10, 2))
        for prefix, gates in [([9], [0, 2, 10, 75]), ([0, 5], [2, 0, 16]), ([], [0, 0, 17, 62])]:
            outcomes = []
            for perm in permutations(gates):
                values = prefix + list(perm)
                history = []
                for _ in range(3):
                    j = select(history)
                    history.append((j, values[j]))
                    if not values[j]:
                        break
                outcomes.append(not history[-1][1])
            self.assertEqual(expectation(model, prefix, gates)*len(outcomes), DENOM*sum(outcomes))

    def test_source_lock(self):
        self.assertEqual(sources(), load(HERE/'results/lock.json'))
