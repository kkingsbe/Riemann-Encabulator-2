"""Small deterministic checks independent of the expensive archive replay."""
from collections import Counter
from copy import deepcopy
import unittest

from ..economy.domain import challenge, lemmas, original, row
from ..economy.experiment import prepare
from ..economy.reference import output
from ..scaling.bank import expand
from ..scaling.policy import digest
from .audit import check_budget, trace
from .ceiling import upper
from .coverage import contained
from .domain import check_premises, gates
from .experiment import ARMS, PRIMARY, SCALE, decode, export, score, scores, test as deploy, train
from .native import HERE, execute, fit
from .reference import Policy, check_fit, groups, menu, verification
from .run import load, sources


class Selection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record, cls.ns = train(9, '8g tests')
        cls.model = cls.record['model']
        cls.truth = {tuple(z): output(*row(lemmas(), z))[0]
                     for field in ('training','tuning') for z in cls.record[field]}
        cls.programs = menu(*cls.model[8:10])
        cls.tasks = challenge(original(), None, 807)[:28]
        cls.rows, cls.offsets = prepare(cls.tasks, lemmas())

    def test_source_lock(self):
        self.assertEqual(sources(), load(HERE/'results/lock.json'))

    def test_independent_fit_and_corruption(self):
        self.assertEqual(check_fit(self.record, '8g tests', self.truth), self.programs)
        changed = deepcopy(self.record)
        changed['model'][24] += 1
        changed['restored'] = digest(changed['model'])
        with self.assertRaisesRegex(ValueError, 'rate mismatch'):
            check_fit(changed, '8g tests', self.truth)

    def test_excludes_transfer(self):
        bad = [(5, 2, 6, 4, 32, 10)]
        with self.assertRaises(ValueError):
            fit(bad, bad)
        self.assertEqual(len(gates()), 109)
        self.assertIn(232, gates())  # majority
        self.assertNotIn(170, gates())  # projection
        f = next(z[1] for z in lemmas() if z[0] == 4)
        with self.assertRaisesRegex(ValueError, 'gate expansion'):
            check_premises(dict(laws=[[6, expand(f, 2, 232, 3)^2, 10, 34]],
                                recipes=[[f, 2, 232]]))

    def test_deduplication_and_empty_discovery(self):
        self.assertEqual(menu(0, 0)[3:], [(), (), ()])
        self.assertEqual(menu(15, 31)[5], ())
        self.assertEqual(menu(2, 15)[4], ())
        self.assertEqual(menu(2, 15)[5], (8194, 9218, 10255))

    def test_dominance_boundary(self):
        self.assertTrue(contained(15, 31))
        self.assertTrue(contained(2, 23))
        self.assertFalse(contained(16, 31))
        self.assertFalse(contained(15, 33))
        evidence = load(HERE/'results/coverage.json')
        for name in SCALE:
            for end, window, runs, found, added, lost in evidence[name]['by_masks']:
                if contained(end, window):
                    self.assertEqual(added, 0)
                self.assertEqual(found-added+lost, evidence[name]['compact'])

    def test_deployment_counts(self):
        totals = load(HERE/'results/audit.json')['totals']
        observed = load(HERE/'results/deployed.json')
        opportunities = load(HERE/'results/opportunities.json')
        for name in SCALE:
            x = totals[name]['learned']['both']
            y = totals[name]['group_compact']['both']
            self.assertEqual(x['visits'], y['visits'])
            self.assertEqual(x['screened']-y['screened'],
                             observed[name]['extra']-observed[name]['missed'])
            self.assertLessEqual(observed[name]['extra'], opportunities[name]['encountered'])
            self.assertLessEqual(opportunities[name]['encountered'], opportunities[name]['offered'])

    def test_bound_is_monotone(self):
        ceiling = load(HERE/'results/ceiling.json')
        measured = load(HERE/'results/summary.json')
        for name, cell in ceiling['cells'].items():
            for arm, effect in cell['effects'].items():
                observed = measured[name][arm]
                self.assertLessEqual(observed['effect'], effect['effect'])
                self.assertLessEqual(observed['interval'][0], effect['interval'][0])
                self.assertLessEqual(observed['interval'][1], effect['interval'][1])

    def test_grouping_by_map_and_width(self):
        laws = [(4,2), (4,4), (4,2), (5,2)]
        a,b,c,d = [(j,0) for j in range(4)]
        self.assertEqual(groups([a,b,c,d], laws), [[a,c],[b],[d]])

    def test_cost_depends_on_reuse(self):
        args = (5,2,4,6,10,34)
        policy = Policy(self.model, self.programs)
        cold = policy.forecast([args], (10255,))
        shared = policy.forecast([args, (5,2,4,8,10,34)], (10255,))
        self.assertLess(shared, 2*cold)
        self.assertGreater(shared, cold)
        policy.compile(args, 1, 0)
        self.assertLess(policy.forecast([args], (10255,)), cold)

    def test_mask_and_restore(self):
        # A synthetic model that always favors the new test.
        state = [0]*35
        state[8] = 2
        state[25] = state[31] = 50000
        def run(arm):
            return execute(self.rows, self.offsets, arm, state)[0]
        initial, removed, restored = run('learned'), run('blocked'), run('learned')
        self.assertEqual(initial, restored)
        self.assertTrue(all(decode(x)[0] == 3 for log in initial[0] for x in log))
        self.assertTrue(all(decode(x)[0] == 0 for log in removed[0] for x in log))
        self.assertEqual(removed[0], run('order')[0])

    def test_direct_meter(self):
        logs, cumulative, _, _ = execute(self.rows, self.offsets, 'direct', self.model)[0]
        cost, cache = 0, set()
        for (_,zs), log, value in zip(self.tasks, logs, cumulative, strict=True):
            for z, entry in zip(zs,log):
                args = row(lemmas(), z)
                defect, _ = output(*args)
                self.assertEqual(decode(entry)[1] == 0, not defect)
                cost += verification(args, defect)
                if not defect and args[4] not in cache:
                    cost += 9*1024
                    cache.add(args[4])
            self.assertEqual(value, cost)

    def test_native_guards(self):
        for offsets in ([0, len(self.rows)], [0,0,len(self.rows)], [1,3]):
            with self.assertRaises(ValueError):
                execute(self.rows, offsets, 'direct', self.model)
        rows = self.rows.copy()
        rows[0,2] = 12
        with self.assertRaises(ValueError):
            execute(rows, self.offsets, 'learned', self.model)
        with self.assertRaises(ValueError):
            execute(self.rows, self.offsets, 'learned', [0]*34)

    def test_audit_rejects_changed_action(self):
        z = self.tasks[0][1][0]
        args = row(lemmas(), z)
        with self.assertRaisesRegex(ValueError, 'action or proof'):
            trace('direct', Policy(self.model, self.programs), [[z]], {z: args},
                  {z: output(*args)[0]}, [16384+1024], Counter())

    def test_boundary_at_exact_budget(self):
        data = [[[1024],[1024]], [10900,21901], [0]*5, [0]*5]
        ns = [3500,7100]
        result = score(data, ns, 100, 100, 1)
        self.assertEqual([result[x] for x in PRIMARY], [1,1,1,2])
        self.assertEqual(result['repeat_work'], 0)
        self.assertEqual(result['repeat_time'], 1)
        check_budget(result, ns, data[1], 1, 100, 100, 1, [True,True])
        result['cold_time'] = 0
        with self.assertRaises(ValueError):
            check_budget(result, ns, data[1], 1, 100, 100, 1, [True,True])

    def test_availability_and_denominators(self):
        block, ns = deploy(export(self.record), '8g holdout')
        held = scores(block, self.ns, ns)['held']
        self.assertEqual(held['learned']['startup'], held['blocked']['startup'])
        self.assertEqual(held['learned']['fit_ns'], held['blocked']['fit_ns'])
        self.assertTrue(held['n'] > held['learned']['cold_total'])
        replay, _ = deploy(export(self.record), '8g holdout')
        self.assertEqual(block, replay)
        cap = upper({p: deepcopy(held) for p in SCALE})['held']
        self.assertTrue(all(cap['learned'][m] >= cap[a][m] for a in ARMS for m in PRIMARY))
        cap['compact']['cold_time'] = cap['n']+1
        with self.assertRaises(ValueError):
            upper({p: deepcopy(cap) for p in SCALE})
