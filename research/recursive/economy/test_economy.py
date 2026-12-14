"""Contracts for learned projections, cold meters, sealed transfer and witnesses."""
from copy import deepcopy
from itertools import product
from random import Random
from unittest import TestCase

from ..codes.truth import REPS
from ..constraints.reference import slide
from ..constraints.synthesis import predictions
from ..scaling.policy import digest
from .audit import check_fit, cut, expected, trace
from .domain import challenge, lemmas, original, row, split, transfer
from .experiment import export, prepare, score, scores, summary, test as assess, timed, train
from .native import ARMS, HERE, execute
from .reference import left_words, output, proof, restricted, right_words
from .run import load, sources


class Proofs(TestCase):
    def test_minimal_projection(self):
        rng = Random(123)
        for n in range(2, 8):
            points = list(range(1 << n))
            rng.shuffle(points)
            a, b = points[:len(points)//3], points[len(points)//3:]
            def separated(m):
                return not {x & m for x in a}.intersection(x & m for x in b)
            for high in (True, False):
                mask = cut(a, b, n, high)
                self.assertTrue(separated(mask))
                for j in range(n):
                    if mask >> j & 1:
                        self.assertFalse(separated(mask ^ (1 << j)))
        with self.assertRaises(ValueError):
            cut([1, 2], [2, 3], 2, True)

    def test_original_tests(self):
        for group in list(original().values())[::8]:
            i, j = group[-1]
            p, f, q, g, _, _ = row(lemmas(), (i, j))
            old = predictions(i, j)
            for n, mask in enumerate(range(1, 32, 2)):
                self.assertEqual(bool(old[n]), bool(proof(p, f, q, g, 10240+mask)))
                ends = sum(proof(p, f, q, g, (event << 10)+mask) for event in (8, 9))
                self.assertEqual(old[n+16], ends)

    def test_longer_counterexample(self):
        f, g = 12152963594459283456, 17149707381026848768
        self.assertEqual(right_words(6, g)[5], {249})
        self.assertIn(249, restricted(6, f, 6, 63))
        self.assertNotIn(249, restricted(6, f, 6, 127))
        self.assertNotIn(249, left_words(6, f, 6, 5))
        self.assertEqual(proof(6, f, 6, g, 10240+63), 0)
        self.assertEqual(proof(6, f, 6, g, 10240+127), 32)
        defect, _ = output(6, f, 6, g, 162, 128)
        self.assertEqual(defect & 768, 0)
        self.assertTrue(defect & 32)
        for w, x in [('111110', '11111111110'), ('111100', '11111111100'),
                     ('111001', '11110111011')]:
            self.assertEqual(slide(f, 6, x), w)
        self.assertFalse(any(slide(f, 6, ''.join(x)) == '1111001'
                             for x in product('01', repeat=12)))

    def test_finite_partition(self):
        data = load(HERE/'results/inventory.json')
        self.assertEqual(data['held']['counts']['bound_misses'], 0)
        self.assertEqual(data['transfer']['counts']['bound_misses'], 50)
        self.assertEqual(data['transfer']['spans']['7'], 50)
        for name in ('held', 'transfer'):
            c = data[name]['counts']
            self.assertEqual(c['joins'], sum(data[name]['spans'].values())+c['valid'])

    def test_transfer_not_filtered(self):
        path = HERE/'results/transfer.json'
        data = load(path)
        laws, pool = transfer(path, digest(data))
        self.assertEqual(len(laws), 1559)
        self.assertEqual(sum(map(len, pool.values())), 14704)
        self.assertEqual(set(pool), {p for p, v in challenge(pool, None, 483)})
        self.assertEqual([[*p, len(z)] for p, z in pool.items()], data['statements'])
        self.assertTrue(all(REPS[r] != REPS[t] for r, t in pool))


class Costs(TestCase):
    def test_credits_only_completed_tasks(self):
        data = [[[0], [4, -512, 0], [-512]], [[15, 1, 1, 1, 1], [30, 3, 2, 2, 2], [45, 4, 3, 3, 3]]]
        result = score(data, 30, 10)
        self.assertEqual((result['cold'], result['warm'], result['three']), (1, 2, 2))
        self.assertEqual(timed(data[0], [12, 29, 45], 30, 2), 1)
        self.assertEqual(score(data, 30, 31)['cold'], 0)
        self.assertEqual(timed(data[0], [12, 29, 45], 30, 31), 0)

    def test_equal_call_limit(self):
        data = [[[4, 5, 6, 7, 8, 0], [-1, -2, -4, 0]], [[4, 1, 5, 0, 0], [9, 5, 5, 0, 0]]]
        result = score(data, 100, 0)
        self.assertEqual((result['cold'], result['three']), (2, 1))

    def test_splits(self):
        for i in range(16):
            g = split(i)
            self.assertEqual(list(map(len, g.values())), [8, 4, 12])
            self.assertEqual(len(set(sum(g.values(), []))), 24)
            for p, recipes in challenge(original(), g['held'], i):
                self.assertIn(REPS[p[0]], g['held'])
                self.assertEqual(len(set(recipes)), min(16, len(original()[p])))

    def test_no_cross_arm_cache(self):
        tasks = challenge(original(), None, 25)[:8]
        rows, offsets = prepare(tasks, lemmas())
        first = execute(rows, offsets, 'direct', [])
        execute(rows, offsets, 'full', [])
        again = execute(rows, offsets, 'blocked', [8194])
        self.assertEqual(first[:2], again[:2])
        self.assertEqual(again[1][-1][2], 0)
        self.assertEqual(again[1][-1][4], 0)
        with self.assertRaises(ValueError):
            execute(rows, [0, 0, len(rows)], 'direct', [])

    def test_projection_orientation(self):
        tasks = challenge(original(), None, 901)[:10]
        for pair, choices in tasks:
            for z in choices[:3]:
                args = row(lemmas(), z)
                defect = output(*args)[0]
                for op in (8194, 9218, 2319, 2063, 7455, 10255, 10271, 10247):
                    rows, offsets = prepare([(pair, [z])], lemmas())
                    log, _, _ = execute(rows, offsets, 'learned', [op])
                    self.assertEqual(log[0], expected(args, defect, 'learned', (op,)))

    def test_seal_and_restoration(self):
        self.assertEqual(sources(), load(HERE/'results/lock.json'))
        rec, _ = train(5, 'test learn')
        truth = {tuple(z): output(*row(lemmas(), z))[0] for z in rec['training']}
        check_fit(rec, 'test learn', truth)
        changed = deepcopy(rec)
        changed['model']['proposed'].append(12)
        with self.assertRaises(ValueError):
            check_fit(changed, 'test learn', truth)

    def test_tampered_evidence(self):
        rec, costs = train(7, 'trial')
        record, clocks = assess(export(rec), 'trial test')
        block = record['panels']['held']
        self.assertEqual(block['arms']['direct'], block['arms']['blocked'])
        z = next(iter(original().values()))[0]
        args = row(lemmas(), z)
        mask, _ = output(*args)
        with self.assertRaises(ValueError):
            trace([(z, args)], {z: mask}, [99999], 'direct', ())
        held = scores(record, costs, clocks)['held']
        for arm in ARMS:
            held[arm] = held['direct']
        test = summary([dict(held=held, transfer=held)]*3)
        self.assertFalse(test['advance'])
        self.assertEqual(test['alpha'], .025/28)
