"""Contracts for structural prediction, held families, and the independent checker."""
from copy import deepcopy
from random import Random
from unittest import TestCase
from unittest.mock import patch

from ..codes.truth import REPS
from ..ranking.proposals import hit
from ..scaling.policy import digest
from . import policy
from .audit import certificates, expand, independent, trace
from .checker import feedback, query
from .domain import DOUBLE, HERE, candidates, double, held_pairs, statements
from .experiment import PANELS, export, permutation, scores, summary, test as assess
from .features import canonical, evidence, layout
from .model import ranker
from .obstruction import certificate
from .policy import ARMS, play, train
from .run import load, sources


class Checks(TestCase):
    def test_shorter_obstruction(self):
        data = certificate()
        self.assertEqual(data, load(HERE/'results/obstruction.json'))
        self.assertEqual(sum(row['blocked'] for row in data['to_112']), 18)
        self.assertEqual({row['second'] for row in data['to_112'] if not row['blocked']}, {1041})

    def test_bank(self):
        main, wide, extra = map(lambda p: set(statements(p)), PANELS)
        self.assertEqual([len(main), len(wide), len(extra)], [192, 224, 160])
        self.assertEqual((len(extra-main), len(extra-wide)), (8, 2))
        self.assertEqual(certificates(), len(extra))

    def test_double(self):
        parent = candidates('double', statements('double')[0], 0)[0][0]
        for recipe in DOUBLE:
            self.assertEqual(double(parent, *recipe), expand((parent, *recipe)))
        with self.assertRaises(ValueError):
            double(parent, 2, 2, 6, 14)

    def test_reports(self):
        rng = Random(20804)
        for k in (6, 7):
            for f in [0]+[rng.getrandbits((1 << k)-1)*2 for _ in range(50)]:
                self.assertEqual(feedback(k, 10, 2, f), independent(k, 10, 2, f))
        self.assertEqual(feedback(6, 10, 2, 0)[-2:], (254, 3))
        with self.assertRaises(ValueError):
            feedback(7, 10, 2, 3)

    def test_evidence(self):
        a = evidence(6, (5, 0, 5, 0, 0))
        b = evidence(6, (5, 5, 0, 0, 0))
        self.assertEqual(a[:4], b[:4])
        self.assertNotEqual(a, b)
        self.assertEqual(a, evidence(7, (10, 0, 10, 0, 0)))

    def test_position_free_even_on_ties(self):
        for panel in PANELS:
            pair = statements(panel)[0]
            items = candidates(panel, pair, 0)
            k = 6 if panel == 'main' else 7
            cols = layout(k, pair, canonical(items))[0].shape[1]
            for order in (items, items[::-1], items[7:]+items[:7]):
                select = ranker([[0]*cols, []], k, pair, order)
                self.assertEqual(order[select(())], canonical(items)[0])


class Evidence(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fit = train((0, '8d unit'))
        cls.record = assess((export(cls.fit), '8d unit test'))

    def test_split(self):
        groups = self.fit['groups']
        self.assertEqual([len(groups[j]) for j in ('fit', 'tune', 'guard', 'held')], [16, 5, 5, 8])
        self.assertEqual(len(set().union(*groups.values())), 34)
        for panel in PANELS:
            rows = held_pairs(panel, groups['held'])
            self.assertFalse(set(groups['fit']) & {REPS[r] for r, _ in rows})
            self.assertEqual(rows, [tuple(x[:2]) for x in self.record['panels'][panel]])

    def test_checkpoint(self):
        methods = self.fit['methods']
        v, (prior, cond) = methods['structural']['spec']
        self.assertEqual(digest(methods['structural']), self.fit['restored'])
        self.assertEqual(methods['masked']['spec'], [v, [prior, []]])
        self.assertEqual(methods['static']['spec'][1], [prior, []])
        self.assertEqual(len(cond), len(prior)+144)
        self.assertEqual(len(methods['severity']['spec'][1][1]), len(prior)+64)
        for a in ARMS:
            self.assertEqual(len(methods[a]['slate']), 8)
            wins, baseline, _ = methods[a]['guard']
            self.assertEqual(methods[a]['accepted'], wins > baseline)

    def test_query_boundary(self):
        spec = self.fit['methods']['structural']['spec']
        for panel in PANELS:
            pair = statements(panel)[0]
            with patch.object(policy, 'query', wraps=query) as checked:
                log, _ = play(panel, pair, 'structural', spec)
            self.assertEqual(checked.call_count, 3)
            self.assertEqual(len(set(j for j, _ in log)), 3)
            self.assertEqual([z.args[2] for z in checked.call_args_list],
                             [candidates(panel, pair, spec[0])[j] for j, _ in log])
        self.assertTrue(hit([0, 1, 509], [[], 0]))
        self.assertFalse(hit([0, 1, 510], [[], 0]))

    def test_reordering_and_mask(self):
        for panel, rows in self.record['panels'].items():
            for r, t, _, tools, stress in rows:
                self.assertEqual(tools[0], stress[0])
                self.assertEqual(tools[0][0][0], tools[2][0][0])
                perm = permutation('8d unit test', 0, panel, (r, t))
                self.assertEqual([j for j, _ in stress[2][0]], list(perm[:3]))

    def test_reject_tampering(self):
        r, t, _, tools, _ = self.record['panels']['double'][0]
        spec = self.fit['methods']['structural']['spec']
        trace('double', (r, t), 'structural', spec, tools[0])
        for change in range(3):
            bad = deepcopy(tools[0])
            if change == 2:
                bad[1] ^= 2
            else:
                j, value = bad[0][0]
                bad[0][0] = (j+int(change == 0), value+int(change == 1))
            with self.assertRaises(ValueError):
                trace('double', (r, t), 'structural', spec, bad)

    def test_seal_and_inference(self):
        self.assertEqual(sources(), load(HERE/'results/lock.json'))
        row = scores(self.record)
        for panel in row.values():
            for a in ARMS:
                panel[a] = deepcopy(panel['structural'])
        result = summary([row]*4)
        self.assertFalse(result['advance'])
        self.assertEqual(result['alpha'], 0.025/32)
        self.assertEqual(result['wide_mean']['static']['interval'], [0., 0.])
