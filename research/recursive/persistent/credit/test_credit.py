"""Controls, exact matching, separation and replay for Closed Loop 7B."""
from copy import deepcopy
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ...codes.truth import REPS
from ..language.engine import deploy
from ..language.environment import CAP
from ..language.study import read
from ..library import digest, encode
from .audit import audit_event, verify_pair
from .engine import CreditEngine
from .environment import ARMS, OUT, panel, split
from .scoring import prediction_summary
from .search import BASE, Search, decision, effects, pair, select, top
from .study import branches, design, fit


class Matching(unittest.TestCase):
    def test_distinct_families(self):
        for i in range(8):
            root = str(i)
            groups = split(root)
            self.assertTrue(all(not set(a) & set(b) for a, b in combinations(groups.values(), 2)))
            for name in ['core', 'credit', 'validation']:
                self.assertEqual({REPS[r[0]] for r in panel(root, name, 3)}, set(groups[name]))
            with self.assertRaises(ValueError):
                panel(root, 'reserve', 1)

    def test_only_differences_earn_credit(self):
        a, b = dict(hits=[[0, 2], [1, 4]], loss=0), dict(hits=[[0, 6]], loss=1000)
        self.assertEqual(effects([a, b]), [1, 2, 1, 0])
        self.assertEqual(effects([b, a]), [-1, 1, 0, 1])
        self.assertEqual(effects([b, b]), [0, 1, 0, 0])

    def test_pair_alignment(self):
        for n in (1, 5, 16):
            for width in range(2, 13):
                for at in (0, min(n, 16-width)):
                    plan = dict(parent=[3]*n, word=[5]*width, copy=[217]*width, at=at)
                    for edit in [False, True]:
                        result = pair(plan, 839, edit)
                        verify_pair(result, plan['parent'], at, plan, edit)
                        self.assertEqual(len(result[0]), min(16, n+width))
                        result[1][at] ^= 1
                        with self.assertRaises(ValueError):
                            verify_pair(result, plan['parent'], at, plan, edit)

    def test_identical_control_kept(self):
        plan = dict(parent=[3, 7, 1], word=[4, 1], copy=[4, 1], at=1)
        first, second = pair(plan, 87)
        self.assertEqual(first, second)

    def test_controls_disagree_as_intended(self):
        values = [[-1, 1, 1, 2], [0, 5, 0, 0], [3, 3, 3, 0]]
        choices = {a: decision(a, values, BASE, 3, 5) for a in 'FMIHDR'}
        self.assertEqual(choices, dict(F=0, M=0, I=1, H=1, D=2, R=2))
        self.assertIsNone(decision('D', values[:2], BASE, 3, 5))
        self.assertIsNone(decision('R', values[:2], BASE, 3, 5))
        self.assertEqual(top(values[2:]*2, 0), 0)
        self.assertIsNone(select(BASE, [], 1, 7))

    def test_uncertainty_blocks_promotion(self):
        from collections import Counter
        data = [Counter(actual=1, first=1, raw=0, direct=1) for _ in range(10)]
        self.assertFalse(prediction_summary(data)['passed'])


class SearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = fit('control-test')['arms']

    def test_equal_budget(self):
        for arm in ARMS:
            for e in self.record[arm]['events']:
                total = len(e['programs'])*12+sum(len(c['results'])*3 for c in e['comparisons'])
                self.assertEqual(total, 240)
                self.assertEqual(e['work'], sum(e['charges'].values()))
                self.assertLessEqual(e['work'], CAP)
                if arm in 'BF':
                    self.assertEqual(len(e['programs']), 20)
                    self.assertFalse(e['comparisons'])

    def test_same_start_and_shared_baseline(self):
        ref = self.record['B']['events'][0]
        for a in ARMS:
            e = self.record[a]['events'][0]
            self.assertEqual(e['programs'][:16], ref['programs'][:16])
            self.assertEqual(e['results'][:16], ref['results'][:16])
        self.assertEqual(ref['programs'], self.record['F']['events'][0]['programs'])
        for a in 'MHR':
            self.assertEqual(self.record[a]['events'][0]['comparisons'],
                             self.record['D']['events'][0]['comparisons'])

    def test_no_usage_on_birth(self):
        for arm in ARMS:
            grant = None
            for e in self.record[arm]['events']:
                self.assertEqual(e['used'], grant)
                grant = e['grant']
                if e['before'] != e['after']:
                    self.assertEqual(arm, 'R')
                    self.assertGreater(e['new'], e['old'])

    def test_no_foresight_in_treatment(self):
        for arm in 'BFIHDR':
            with self.assertRaises(ValueError):
                Search('future', arm).step(override=None)
        with self.assertRaises(ValueError):
            Search('future', 'M').step(override=4)

    def test_exhaustive_one_step(self):
        job = Search('control-test', 'M')
        options = list(branches(job))
        self.assertEqual(job.round, 0)
        choices = [r['pick'] for _, r in options]
        self.assertEqual(choices, [None]+list(range(len(options[0][1]['plans']))))
        self.assertIn(job.step(), [r for _, r in options])

    def test_reject_changed_reward(self):
        from collections import Counter
        e = deepcopy(self.record['D']['events'][0])
        e['values'][0][0] += 1
        with self.assertRaises(ValueError):
            audit_event(Counter(), e, 'D', 'control-test', {})


class JournalTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.case = OUT/'example'

    def test_resume_preserves_credit(self):
        job = CreditEngine.start(self.base/'resume', 'continued')
        list(job.run(3))
        other = CreditEngine(job.path)
        self.assertEqual(job.search.history, other.search.history)
        self.assertEqual(job.search.grant, other.search.grant)
        self.assertEqual(job.step(), uninterrupted('continued', 4))

    def test_cut_and_restore(self):
        record = read(self.case/'intervention.json')
        full = CreditEngine(self.case/'journal')
        cut = full.fork(self.base/'cut', cut=record['cut'])
        i = record['cut'][0]
        self.assertIsNone(cut.history[i]['used'])
        self.assertTrue(full.history[i]['used'])
        self.assertEqual(cut.fork(self.base/'restore').head, full.head)
        self.assertEqual(full.fork(self.base/'direct', arm='D').head, record['direct']['head'])

    def test_semantic_tamper(self):
        job = CreditEngine.start(self.base/'bad', 'tamper')
        job.step()
        path = job.path/'00000001.json'
        doc = read(path)
        doc['body']['data']['pick'] = 12
        doc['hash'] = digest(doc['body'])
        path.write_bytes(encode(doc))
        with self.assertRaises(ValueError):
            CreditEngine(job.path)

    def test_portable(self):
        self.assertEqual(deploy(read(self.case/'package.json'), read(self.case/'tasks.json')),
                         read(self.case/'solution.json'))

    def test_stage_integrity(self):
        self.assertEqual(design(), read(OUT/'lock.json'))
        self.assertEqual(digest(design()), read(OUT/'opportunity/seed.json')['parent'])
        self.assertTrue(read(OUT/'opportunity/summary.json')['passed'])
        self.assertFalse(read(OUT/'development/summary.json')['passed'])
        self.assertFalse((OUT/'assessment').exists())


def uninterrupted(root, rounds):
    search = Search(root, 'R')
    return [search.step() for _ in range(rounds)][-1]
