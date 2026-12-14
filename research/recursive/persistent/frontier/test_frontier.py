"""Small exhaustive counterchecks and integrity tests for Closed Loop 7G."""
from itertools import permutations
from unittest import TestCase, main
from unittest.mock import patch

from . import trial
from .audit import exhaustive, proof_cover
from .problem import INF, ordering, workload
from .score import contrast, score
from .solver import Solver
from .study import OUT, ORDERS, design, entries, read
from .verifier import Judge
from ..library import digest


def brute(graph, closed):
    costs = {(u, v): w for i, (u, v, w) in enumerate(graph['arcs']) if not closed >> i & 1}
    n = graph['length']
    value = INF
    for seq in permutations(range(1, n+1)):
        labels = [costs.get(e) for e in zip((0,)+seq, seq)]
        if None in labels:
            continue
        if all(sum(labels[i:i+d]) != sum(labels[i+d:i+d+d])
               for d in range(1, n//2+1) for i in range(n-2*d+1)):
            value = min(value, sum(labels))
    return value


def line(*labels):
    return dict(length=len(labels), arcs=[[j, j+1, d] for j, d in enumerate(labels)])


class FrontierTests(TestCase):
    def test_ordering_preserves_cases(self):
        case = workload('repeat')
        self.assertEqual(case, workload('repeat'))
        masks = case['variants']
        self.assertEqual(len(set(masks)), 192)
        self.assertNotIn(0, masks)
        self.assertCountEqual(ordering(masks, 'grouped'), masks)
        self.assertEqual(ordering(masks, 'mixed'), masks)
        with self.assertRaises(ValueError):
            ordering(masks, 'adaptive')

    def test_exhaustive_minima_with_reopenings(self):
        for n in range(4, 8):
            case = workload('small', n=n, length=12)
            graph = case['graph']
            masks = [0, *case['variants'], 0, (1 << len(graph['arcs']))-1, 0]
            truth = [brute(graph, c) for c in masks]
            judge = Judge(graph)
            for style in ('scan', 'guard', 'restart', 'global', 'direct'):
                for depth in (0, 2, -n, n):
                    solver = Solver(graph, style, depth=depth)
                    for j, c in enumerate(masks):
                        if j == 8:
                            solver.checkpoint()
                        ans = solver.answer(c)
                        self.assertEqual(ans[0], truth[j], (n, style, depth, j))
                        judge.check(c, ans)

    def test_cached_windows(self):
        case = workload('window', n=8, length=4)
        for closed in case['variants']:
            price = brute(case['graph'], closed)
            for h in (2, 4, 6, 8):
                solver = Solver(case['graph'], 'direct', horizon=h)
                self.assertEqual(solver.answer(closed)[0], price)
                self.assertEqual(solver.answer(closed)[0], price)

    def test_distinct_first_toll(self):
        graph = dict(length=3, arcs=[[0, 1, 1], [1, 2, 1], [2, 3, 2], [1, 3, 3], [3, 2, 2]])
        solver = Solver(graph, 'scan')
        self.assertEqual(solver.dp[12*4+1], (1, 3, 5))
        self.assertEqual(solver.answer(0), (6, bytes([0, 1, 3, 2])))

    def test_degree_failure_reopens(self):
        solver = Solver(line(1, 2, 3), 'scan')
        self.assertEqual([solver.answer(m)[0] for m in (0, 1, 0)], [6, INF, 6])
        self.assertEqual(solver.count['degree_failure'], 1)

    def test_long_block(self):
        graph = line(1, 3, 1, 3)
        self.assertEqual(Solver(graph, 'scan').answer(0), (INF, None))
        judge = Judge(graph)
        judge.check(0, (INF, None))
        with self.assertRaisesRegex(ValueError, 'equal consecutive'):
            judge.check(0, (8, bytes(range(5))))

    def test_invalid_claims(self):
        graph = line(1, 2, 3)
        judge = Judge(graph)
        for closed, cost, path in [(0, 6, [0, 1, 2, 2]), (1, 6, list(range(4))),
                                   (0, 7, list(range(4))), (0, INF, None), (0, True, [])]:
            with self.assertRaises(ValueError):
                judge.check(closed, (cost, path))
        with self.assertRaisesRegex(ValueError, 'beats the claim'):
            exhaustive(graph, [1, 0], [INF, 7])
        self.assertGreater(exhaustive(graph, [1, 0], [INF, 6]), 0)

    def test_cover_rejects_lost_or_overpriced_term(self):
        graph = line(1, 2, 3)
        solver = Solver(graph, 'scan')
        self.assertEqual(proof_cover(graph, solver), [1, 0])
        root = solver.live[0].pop()
        with self.assertRaisesRegex(ValueError, 'uncovered'):
            proof_cover(graph, solver)
        solver.live[7].append(root)
        with self.assertRaisesRegex(ValueError, 'unsafe'):
            proof_cover(graph, solver)

    def test_cover_rejects_false_guard(self):
        graph = line(1, 2, 3)
        solver = Solver(graph, 'scan')
        solver.answer(0)
        self.assertEqual(proof_cover(graph, solver), [0, 1])
        price, path, bits = solver.found.pop()
        solver.found.append((price, path, bits ^ 1))
        with self.assertRaisesRegex(ValueError, 'completed'):
            proof_cover(graph, solver)

    def test_fallback(self):
        graph = dict(length=3, arcs=[[0, 1, 1], [1, 2, 2], [2, 3, 3], [0, 2, 3],
                                     [2, 1, 5], [1, 3, 6]])
        solver = Solver(graph, 'global', slack=0)
        self.assertEqual(solver.answer(1)[0], 14)
        self.assertEqual(solver.count['fallback'], 1)
        self.assertEqual(solver.answer(0)[0], 6)

    def test_checkpoint_charges_and_repeatability(self):
        case = workload('journal', n=6, length=100)
        a, b = [trial.execute(case['graph'], case['variants'], 'learn')[0] for _ in range(2)]
        self.assertEqual(a, b)
        self.assertEqual(a['cost'], sum(a['ledger'].values()))
        self.assertEqual(a['cost'], a['curve'][-1])
        self.assertEqual(a['delivery'], digest(a['answers']))
        self.assertEqual(len(a['checkpoint']), 1)
        for key in ('digest', 'serialize', 'load'):
            self.assertEqual(a['ledger'][key], (a['checkpoint'][0][1]+7)//8)
        self.assertGreater(a['counts']['discarded'], 0)

    def test_work_cap(self):
        with patch.object(trial, 'COST_LIMIT', 1), self.assertRaisesRegex(ValueError, 'cap'):
            trial.execute(line(1, 2, 3), [0], 'learn')

    def test_hindsight_is_stronger_than_fixed(self):
        rows = [dict(learn=7, a=5, b=12), dict(learn=7, a=11, b=5)]
        result = contrast(rows, ('learn', 'a', 'b'), 400)
        self.assertEqual(result['leader'], 'a')
        self.assertGreater(result['saving'], 0)
        self.assertLess(result['oracle'], 0)
        self.assertLess(result['interval'][0], 0)

    def test_primary_gate_recomputed(self):
        self.assertEqual(read(OUT/'lock.json'), design())
        folder = OUT/'assessment'
        rows = list(entries(folder/'receipts.jsonl.gz'))
        times = read(folder/'time.json')['records']
        result = score(rows, times)
        recorded = read(folder/'summary.json')
        self.assertTrue(result['passed'])
        for order in ORDERS:
            self.assertEqual(result[order], recorded[order])
            self.assertEqual(result[order]['work']['wins'], 24)
            self.assertEqual(result[order]['solved'], 4604)


if __name__ == '__main__':
    main()
