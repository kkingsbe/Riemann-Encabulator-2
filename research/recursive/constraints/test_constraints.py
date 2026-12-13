"""Tests for the search language, public information boundary and evidence."""
from copy import deepcopy
from random import Random
from unittest import TestCase
from unittest.mock import patch

from ..codes.truth import REPS
from ..routing.catalogue import index, joins, lemmas
from ..scaling.policy import digest
from ..structural.audit import independent
from ..structural.obstruction import exclude
from . import policy
from .audit import trace
from .domain import HERE, RESERVE, check, construct, cost, earlier, menu, panels
from .experiment import export, scores, summary, test as assess
from .limits import minimum
from .policy import ARMS, play, select, split, train
from .proof import compatible, corroborate, parents, reference_mask
from .reference import rebuild, residual, verify
from .run import load, sources
from .synthesis import HAND, LITERALS, PROGRAMS, budget, predictions

import numpy as np


class Logic(TestCase):
    def test_dictionary(self):
        self.assertEqual(len(set(PROGRAMS)), 529)
        self.assertEqual(len(set(LITERALS)), 32)
        self.assertEqual(sum(len(p) == 2 for p in PROGRAMS), 496)
        self.assertEqual(budget()['intersections_per_join'], 160)

    def test_population(self):
        self.assertTrue(set(panels()['transfer']).isdisjoint(earlier()))
        self.assertEqual(len(panels()['transfer']), 12)
        self.assertEqual(len(panels()['held']), 89)
        self.assertEqual({REPS[r] for r, _ in panels()['transfer']}, set(RESERVE))
        for seed in range(40):
            groups = split(seed)
            self.assertEqual(list(map(len, groups.values())), [17, 5, 5, 8])
            families = sum(groups.values(), [])
            self.assertEqual(len(set(families)), 35)
            self.assertTrue(set(families).isdisjoint(RESERVE))

    def test_scalar(self):
        rng = Random(805)
        for f in [0]+[2*rng.getrandbits(255) for _ in range(12)]:
            a = cost((10, 162), f)
            self.assertEqual(a, residual((10, 162), f))
            self.assertEqual(a, independent(8, 10, 162, f)[0])
        for f in (1, 2**256, -2):
            with self.assertRaises(ValueError):
                cost((10, 162), f)
        with self.assertRaises(ValueError):
            verify((10, 162), 0)

    def test_independent_construction(self):
        for panel in ('held', 'transfer'):
            p = panels()[panel][0]
            for v in (0, 5):
                items = menu(panel, p, v, 57)
                self.assertEqual(len(set(items)), 25)
                for item in items:
                    self.assertEqual(construct(item), rebuild(item))

    def test_outputs_and_endpoints(self):
        for panel in ('held', 'transfer'):
            for pair in panels()[panel][::9]:
                i, j = joins(8, *pair)[0]
                observed = independent(8, *pair, construct((i, j)))
                truth = observed[3] | observed[4] << 8
                rules = predictions(i, j)
                self.assertEqual(rules[HAND[0]], sum(1 << int(t, 2) for t in exclude(i, j)))
                for n, defects in enumerate(rules):
                    self.assertEqual(defects, corroborate(i, j, n))
                    self.assertFalse(defects & ~truth)

    def test_endpoint_example(self):
        self.assertEqual(lemmas()[1295][3], lemmas()[243][2])
        before, after = compatible(1295, 243, 15, True)
        self.assertTrue(before.isdisjoint(after))
        self.assertTrue(before and after)
        self.assertEqual(predictions(1295, 243)[23], 512)
        self.assertFalse(exclude(1295, 243))

    def test_padded_budget(self):
        self.assertEqual(select([2, 1, 0, 3], [15], [0]), [2, 1, 0])
        self.assertEqual(select([2, 1, 0, 3], [6], [0]), [0, 3, 2])
        self.assertEqual(select([2, 1, 0, 3], [6], []), [2, 1, 0])

    def test_minimum(self):
        self.assertEqual(minimum([1, 2, 3, 4]), [[2, 3]])
        self.assertEqual(minimum([0, 0]), [[]])

    def test_post_run_span_six_bound(self):
        # Neither of these checks needs the composite to make its prediction.
        src, dst, _ = index()
        total = rejected = 0
        for r in src:
            for t in dst:
                if REPS[r] == REPS[t]:
                    continue
                for i, j in joins(8, r, t):
                    p, f = lemmas()[i][:2]
                    q, g = lemmas()[j][:2]
                    possible = reference_mask(p, f, q, 63)
                    triples = {o for w, o in parents(q, g) if w in possible}
                    endpoint = any(set.isdisjoint(*compatible(i, j, (1 << q)-1, side))
                                   for side in (False, True))
                    prediction = endpoint or len(triples) < 8
                    actual = independent(8, r, t, construct((i, j)))[0]
                    self.assertEqual(prediction, bool(actual))
                    total += 1
                    rejected += int(prediction)
        self.assertEqual((total, rejected), (4278, 2704))


class Pipeline(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fit = train((0, 'unit'))
        cls.record = assess((export(cls.fit), 'evaluation'))

    def test_checkpoint_and_selection(self):
        model = self.fit['model']
        info = model['induction']
        decision = tuple(info['program'])
        self.assertEqual(max(info['coverage']), info['coverage'][PROGRAMS.index(decision)])
        self.assertGreater(info['covered'], 0)
        self.assertLessEqual(info['covered'], info['failed'])
        self.assertEqual(digest(self.fit['methods']['static']), self.fit['removed'])
        self.assertEqual(digest(self.fit['methods']['learned']), self.fit['restored'])
        _, _, weights, specs = export(self.fit)
        self.assertEqual(len(weights), 157)
        self.assertEqual(len(specs), len(ARMS))
        self.assertEqual(specs[0][0], specs[-1][0])
        self.assertEqual(specs[-1][1], [])

    def test_three_queries(self):
        pair = panels()['transfer'][1]
        _, _, weights, specs = export(self.fit)
        with patch.object(policy, 'check', wraps=check) as checked:
            log, _ = play('transfer', pair, specs[0], np.array(weights), {}, 78)
        self.assertEqual(checked.call_count, 3)
        self.assertEqual(len(set(j for j, _ in log)), 3)
        proposed = menu('transfer', pair, specs[0][0], 78)
        self.assertEqual([c.args[2] for c in checked.call_args_list], [proposed[j] for j, _ in log])

    def test_mask_and_negative_control(self):
        for panel, rows in self.record['panels'].items():
            for _, _, outputs, extra in rows:
                self.assertFalse(outputs[-1][1] and not outputs[0][1])
                if panel == 'double':
                    self.assertEqual(outputs[0], outputs[-1])
                self.assertNotIn(extra[0], [j for j, loss in outputs[1][0]])

    def test_tampering(self):
        r, t, outputs, _ = self.record['panels']['transfer'][0]
        v = self.fit['methods']['learned']['spec'][0]
        items = menu('transfer', (r, t), v, policy.key('evaluation', 0, 'transfer', (r, t)))
        chosen = [j for j, _ in outputs[0][0]]
        trace(8, (r, t), items, chosen, outputs[0])
        for step in range(4):
            altered = deepcopy(outputs[0])
            if step == 3:
                altered[1] ^= 2
            else:
                j, cost_ = altered[0][step]
                altered[0][step] = j, cost_+1
            with self.assertRaises(ValueError):
                trace(8, (r, t), items, chosen, altered)

    def test_locked_decision(self):
        self.assertEqual(load(HERE/'results/lock.json'), sources())
        data = scores(self.record)
        for panel in data.values():
            for arm in ARMS:
                panel[arm] = panel['static']
        stats = summary([data]*3)
        self.assertFalse(stats['advance'])
        self.assertEqual(stats['alpha'], .025/28)
        self.assertEqual(stats['transfer_mean']['static']['interval'], [0., 0.])
