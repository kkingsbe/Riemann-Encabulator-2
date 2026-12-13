"""Study 8B contracts, proof checks, equivalence and intervention tests."""
from copy import deepcopy
from random import Random
from unittest import TestCase

from ..codes.truth import REPS
from ..discovery.independent import loss
from ..library.tools import transfer
from ..scaling.native import evaluate
from ..scaling.policy import EXPERT, digest
from .audit import check_proof
from .catalogue import HERE, apply, joins
from .ceiling import counts
from .cover import certificate
from .experiment import exclusive, export, scores, summary, test as assess
from .native import expert, losses, trial
from .policy import (ALLOCATIONS, ARMS, attempt, bank, decide, fit_rule, pairs, plan,
                     split, tail_win, train)
from .reference import reconstruct, trajectory
from .run import load, sources


class Mathematics(TestCase):
    def test_verified_bank(self):
        self.assertEqual((len(bank()[6]), len(bank()[7])), (192, 224))
        self.assertEqual(len(set(bank()[7])-set(bank()[6])), 34)
        self.assertTrue(set(transfer()) <= set(bank()[6]))
        self.assertTrue(all(attempt(6, r, t, 'combined', 0)[0] for r, t in transfer()))

    def test_minimum_cover(self):
        saved = load(HERE/'results/cover.json')
        self.assertEqual(digest(certificate()), digest(saved))
        self.assertEqual(saved['minimum'], 22)
        self.assertEqual(sum(len(c['covers']) == 2 for c in saved['representatives']), 6)

    def test_reference_recipes(self):
        for k in (6, 7):
            for r, t in bank()[k][::13]:
                for recipe in plan(k, r, t, 'combined', 3):
                    self.assertEqual(apply(k, r, t, recipe), reconstruct(k, recipe))
        with self.assertRaises(ValueError):
            apply(6, 10, 2, (-1, 1))

    def test_scalar_defects(self):
        rng = Random(103)
        for k in (6, 7):
            fs = [0, 2, (1 << (2**k))-2] + [2*rng.getrandbits(2**k-1) for _ in range(18)]
            for r, s in bank()[k][::39]:
                self.assertEqual(losses(k, r, s, fs), [loss(k, r, s, f >> 1) for f in fs])

    def test_unchanged_and_wide_trajectories(self):
        for k in (6, 7):
            tasks = [(r, s, 17*i) for i, (r, s) in enumerate(bank()[k][::47])]
            got = expert(k, tasks)
            self.assertEqual(got, [trajectory(k, *row) for row in tasks])
            if k == 6:
                orig = evaluate([EXPERT], [(6, *row, 512) for row in tasks])[0].tolist()
                self.assertEqual(got, [[v, w*2, t] for v, w, t in orig])

    def test_native_bounds(self):
        for fs in [[3], [-2], [2**128], []]:
            with self.assertRaises(ValueError):
                losses(7, 10, 2, fs)
        with self.assertRaises(ValueError):
            expert(7, [(214, 250, -1)])
        with self.assertRaises(ValueError):
            trial(6, 10, 2, plan(6, 10, 2, 'gate', 1)[:24])

    def test_first_hit_and_reject_tampering(self):
        result = attempt(6, 10, 2, 'combined', 0)
        self.assertEqual(check_proof(6, 10, 2, 'combined', 0, 0, result), 1)
        with self.assertRaises(ValueError):
            check_proof(6, 10, 2, 'combined', 0, 0, (result[0], result[1]^2, 0))
        self.assertTrue(tail_win([0, 2, 487], (0, 0, 12)))
        self.assertFalse(tail_win([0, 2, 488], (0, 0, 12)))
        self.assertTrue(tail_win([0, 2, 488], (0, 0, 999)))


class Decision(TestCase):
    def test_threshold_and_ablation(self):
        examples = [((0,), {'gate': 1, 'compose': 0}), ((1,), {'gate': 0, 'compose': 1})]
        rule = fit_rule(examples, ('gate', 'compose'), [(0, 1)])
        self.assertEqual(decide(rule, (1,)), 'compose')
        self.assertEqual(decide(rule, (0,)), 'gate')
        blocked = fit_rule(examples, ('gate', 'compose'), [])
        self.assertEqual(decide(blocked, (1,)), 'gate')

    def test_splits(self):
        for i in range(24):
            g = split(i)
            self.assertEqual([len(f) for f in g.values()], [16, 5, 5, 8])
            self.assertEqual(len(set().union(*g.values(), exclusive())), 38)
            self.assertTrue(set(pairs(6, g['held'])) & set(transfer()))

    def test_dominance(self):
        for k in (6, 7):
            self.assertEqual(counts(k, 0)['extra'], 0)
        for r, t in bank()[6][::19]:
            for cap, action in zip([0, 1, 5, 25], ALLOCATIONS):
                z = plan(6, r, t, action, 0)
                self.assertEqual(len(z), 25)
                self.assertEqual(sum(len(recipe) == 2 for recipe in z), min(cap, len(joins(6, r, t))))

    def test_freeze_and_restore(self):
        fit = train((0, 'testing'))
        for arm in ('learned', 'flexible'):
            self.assertEqual(digest(fit['methods'][arm]), fit['restored'][arm])
        self.assertEqual(fit['methods']['flexible'], fit['methods']['constant'])
        clean = deepcopy(fit)
        clean['observations'] = clean['memory'] = None
        self.assertEqual(export(clean), export(fit))
        row = assess((export(fit), 'holdout'))
        self.assertEqual(len(row['deployed']), len(ARMS))
        row['deployed'] = [False]*len(ARMS)
        data = scores(row)
        self.assertTrue(all(data['main'][a]['gain'] == 0 for a in ARMS))
        self.assertFalse(summary([data]*4)['advance'])

    def test_source_integrity(self):
        self.assertEqual(load(HERE/'results/lock.json'), sources())
