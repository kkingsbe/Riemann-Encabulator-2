from copy import deepcopy
from itertools import permutations
import unittest

from . import learn, tasks, policy, solve, verify
from .study import OUT, sealed, entries
from .audit import raw_shapes
from ..library import digest


class TestImplications(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = sealed(OUT)
        cls.examples = {f: next(entries(OUT/'assessment'/(f+'.jsonl.gz'))) for f in tasks.FAMILIES}

    def test_all_four_gap_hypotheses(self):
        for mask in range(1024):
            self.assertEqual(learn.specialize(self.book, 4, mask, solve.Meter()),
                             policy.rebuild(4, mask, solve.Meter()))

    def test_all_relaxed(self):
        for k in range(3, 9):
            cheap = learn.specialize(self.book, k, 0, solve.Meter())
            self.assertEqual(cheap, [a+b+k-2 for a in range(1, 7) for b in range(1, 7)])

    def test_empty_clause(self):
        cell = next(c for layer in self.book['bank'] for c in layer
                    if c['prices'] and not any(v >> (len(c['prices'])-1) & 1 for v in c['planes']))
        self.assertLess(cell['prices'][-1], cell['cap'])

    def test_subset_compression(self):
        from collections import Counter
        words = {1:[0, 1, 2, 4], 3:[0, 1, 2, 5], 2:[0, 1, 2, 3]}
        cell, reps = learn.prune(words, 2, Counter())
        self.assertEqual(reps, [words[2], words[1]])
        self.assertEqual(cell['planes'], [2, 1])

    def test_malformed_theorem(self):
        item = next(entries(OUT/'source.jsonl.gz'))
        item['frozen']['bank'][0][0]['planes'][-1] ^= 1
        with self.assertRaisesRegex(ValueError, 'clauses'):
            verify.source_proof(learn.SOURCE, item)

    def test_reject_extra_premise(self):
        for row in self.examples.values():
            evil = deepcopy(row['evidence']['masks'])
            for group in evil:
                all_bits = (1 << len(learn.positions(group[1])))-1
                if group[2] != all_bits:
                    group[2] = all_bits
                    break
            with self.assertRaisesRegex(ValueError, 'hypothesis'):
                verify.side_conditions(row['question'], evil)

    def test_reject_invalid_query(self):
        with self.assertRaises(ValueError):
            learn.specialize(self.book, 4, 1 << 10, solve.Meter())
        bad = deepcopy(self.examples['route']['question'])
        bad['arcs'][0][-1] = 7
        with self.assertRaises(ValueError):
            solve.solve(bad, self.book, 'transfer')

    def test_routes_ignore_tolls_and_names_in_split(self):
        orig = self.examples['route']['question']
        q = deepcopy(orig)
        n = q['length']
        q['arcs'] = [[n-i, n-j, 7-d] for i, j, d in q['arcs']]
        self.assertEqual(tasks.shape(orig), tasks.shape(q))
        self.assertEqual(raw_shapes(orig), raw_shapes(q))

    def test_tree_reflections_not_new_shapes(self):
        orig = self.examples['tree']['question']
        q = deepcopy(orig)
        for attr in ('leaves', 'landmarks'):
            q[attr] = sorted(q['length']-i for i in q[attr])
        self.assertEqual(tasks.shape(orig), tasks.shape(q))
        self.assertEqual(raw_shapes(orig), raw_shapes(q))

    def test_blind_reuse_loses_a_real_optimum(self):
        for row in self.examples.values():
            self.assertGreater(row['unsafe']['result'][0], row['scores']['transfer']['result'][0])
            with self.assertRaisesRegex(ValueError, 'cheaper'):
                verify.prove(row['question'], row['unsafe']['result'])

    def test_reject_invalid_witness(self):
        for row in self.examples.values():
            bad = deepcopy(row['scores']['transfer']['result'])
            bad[1][-1] = 0
            with self.assertRaises(ValueError):
                verify.witness(row['question'], bad)

    def test_no_book_mutation(self):
        before = digest(self.book)
        for row in self.examples.values():
            fresh = solve.solve(row['question'], self.book, 'transfer')
            self.assertEqual(fresh, row['scores']['transfer'])
        self.assertEqual(before, digest(self.book))

    def test_arbitrary_route_brute_force(self):
        q = tasks.draw('route', 'tiny', 8)
        weights = {(i, j):d for i, j, d in q['arcs']}
        best = 127
        for seq in permutations(range(1, 9)):
            costs = [weights.get((i, j)) for i, j in zip((0,)+seq, seq)]
            if None in costs:
                continue
            if all(sum(costs[i:i+d]) != sum(costs[i+d:i+2*d])
                   for d in range(1, 5) for i in range(9-2*d)):
                best = min(best, sum(costs))
        self.assertEqual(best, solve.solve(q, self.book, 'transfer')['result'][0])

    def test_distinct_frozen_results(self):
        # The same initial pair at the same offset needs different weakening.
        results = []
        for f in tasks.FAMILIES:
            _, matrix = policy.compile_moves(self.examples[f]['question'], self.book,
                                             'transfer', solve.Meter())
            results.append(matrix[0, 4][1])
        self.assertEqual(results, [7, 8])


if __name__ == '__main__':
    unittest.main()
