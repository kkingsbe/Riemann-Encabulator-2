"""Regression checks for conditional proofs, selection, audit and persistence."""
from collections import Counter
from copy import deepcopy
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ..library import digest
from ..reductions.rules import Rulebook
from ..reductions.study import read
from ...integrals.fields import monomials
from .archive import BOOK, opportunity
from .audit import audit_run
from .engine import SchedulingEngine, settings
from .environment import check, excluded, template, canonical
from .kernel import Program, learn
from .pivots import compile_pair, scaled
from .run import deploy
from .scheduler import Scheduler, signature
from .study import OUT, design, flatten, target


class Plans(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        evidence = json.loads(gzip.decompress((OUT/'proofs.json.gz').read_bytes()))
        cls.cases = evidence['mixed']['entries']
        cls.rs = evidence['mixed']['runs']['adaptive']
        cls.first = cls.cases[0]['case']
        cls.body = learn(cls.first)[1]

    def test_lowering_requires_theorem(self):
        self.assertEqual(compile_pair(BOOK), -1)
        with self.assertRaises(ValueError):
            compile_pair(Rulebook())
        bad = deepcopy(BOOK)
        bad.records[bad.dispatch[3,]]['weights'][0][0][0] *= -1
        with self.assertRaises(ValueError):
            compile_pair(bad)

    def test_exact_ratio(self):
        self.assertEqual(3*scaled(1, 3), 1)
        self.assertIs(type(scaled(-4, 2)), int)
        self.assertEqual(scaled(scaled(-4, 3), 2), scaled(-2, 3))

    def test_proofs_on_both_signs(self):
        for sign in (True, False):
            case = next(e['case'] for e in self.cases if bool(e['witness']) == sign)
            cold, body, _ = learn(case)
            trial = Program(body).execute(case)
            self.assertEqual(trial['answer'], cold['answer'])
            self.assertEqual(trial['pivots'], len(monomials(case['degree']))-1)
            self.assertEqual(check(case, trial), int(sign))

    def test_charge_cache_and_cut(self):
        plan = Program(self.body)
        cut = plan.execute(self.first, ceiling=0)
        self.assertEqual(cut['outcome'], 'cut')
        self.assertIsNone(cut['answer'])
        self.assertGreater(cut['charges']['compile'], 0)
        repeat = plan.execute(self.first)
        self.assertNotIn('compile', repeat['charges'])
        self.assertIsNotNone(repeat['answer'])

    def test_missing_equation_cannot_reject(self):
        bad = deepcopy(self.body)
        bad['steps'][0][0] = [60, 0, 0]
        attempt = Program(bad).execute(self.first, repair=True)
        self.assertEqual(attempt['outcome'], 'missing')
        self.assertIsNone(attempt['answer'])

    def test_duplicate_and_unknown_instructions(self):
        for k in (0, 1):
            bad = deepcopy(self.body)
            bad['steps'][0][k] = bad['steps'][1][k]
            with self.assertRaises(ValueError):
                Program(bad)
        with self.assertRaises(ValueError):
            Program(dict(self.body, code='x'))

    def test_unsupported_premise(self):
        case = dict(self.first, known=[[1, 0, 0, 1]])
        with self.assertRaises(ValueError):
            Program(self.body).execute(case)
        with self.assertRaises(ValueError):
            Scheduler('cold', -1).process(case)

    def test_repaired_descendant_is_executable(self):
        for i in (66, 131):
            t = self.rs[i-1]['attempt']
            self.assertTrue(t['edits'])
            trial = Program(t['successor']).execute(self.cases[i-1]['case'])
            self.assertEqual(trial['answer'], t['answer'])
            self.assertFalse(trial['edits'])
        self.assertEqual(self.rs[216]['attempt']['key'], self.rs[130]['proposal'])

    def test_proof_checker_detects_edit_tampering(self):
        altered = deepcopy(self.rs[:15])
        altered[-1]['attempt']['edits'][0][1] = 0
        with self.assertRaises(ValueError):
            audit_run(self.cases[:15], altered, Counter())

    def test_portable(self):
        doc = read(OUT/'example_catalog.json')
        self.assertEqual(deploy(doc, read(OUT/'case.json')), read(OUT/'solution.json'))
        doc['plans'][0]['key'] = 'wrong'
        with self.assertRaises(ValueError):
            Scheduler.load(doc, -1)

    def test_feedback_retries(self):
        obj = Scheduler('adaptive', -1)
        obj.feedback[4, 90].update(trials=2, net=-1)
        self.assertEqual([obj.choose(4, 91) for _ in range(8)], [False]*7+[True])
        self.assertFalse(obj.choose(5, 0))
        self.assertTrue(obj.choose(4, 100))

    def test_no_answer_features(self):
        other = deepcopy(self.first)
        other['slot'], other['witness'] = 8, []
        for f in other['field']:
            for row in f:
                row[-1] *= 2
        self.assertEqual(signature(self.first), signature(other))
        self.assertEqual(Scheduler('adaptive', -1).process(self.first),
                         Scheduler('adaptive', -1).process(dict(self.first, slot=9, witness=None)))

    def test_multiple_free_variables_do_not_admit(self):
        case = dict(degree=4, field=[[[0, 0, 0, 1]], [], []], known=[])
        r, body, _ = learn(case)
        self.assertIsNone(body)
        self.assertTrue(r['answer'])
        self.assertGreater(check(case, r), 1)

    def test_public_draw_and_support_exclusion(self):
        seed = read(OUT/'seed.json')
        self.assertEqual(digest(design()), seed['lock'])
        supports = {canonical(template(seed['public'], e['panel'], e['family'])) for e in self.cases}
        self.assertEqual(len(supports), 24)
        self.assertFalse(supports & excluded())

    def test_opportunity(self):
        self.assertEqual(opportunity(), read(OUT/'preflight.json')['schedules'])

    def test_journal(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'trial'
            obj = SchedulingEngine.start(path, settings(read(OUT/'seed.json')['public']))
            obj.step()
            recovered = SchedulingEngine(path)
            self.assertEqual(recovered.export(), obj.export())
            with patch('research.recursive.persistent.scheduling.engine.commit', side_effect=OSError):
                with self.assertRaises(OSError):
                    recovered.step()
            self.assertEqual(recovered.status(), obj.status())
            recovered.step()
            self.assertEqual(flatten(recovered), self.rs[:80])
            fork = recovered.fork(Path(d)/'alt', cut=target(self.rs))
            self.assertEqual(flatten(fork)[14]['saved'], 'withdrawn')
            self.assertNotEqual(fork.head, recovered.head)
            with self.assertRaises(ValueError):
                recovered.fork(Path(d)/'invalid', cut=[1, 'unknown'])
            p = path/'00000002.json'
            p.write_bytes(p.read_bytes()+b' ')
            with self.assertRaises(ValueError):
                SchedulingEngine(path)


if __name__ == '__main__':
    unittest.main()
