"""Proof soundness, history isolation, transfer and regression tests."""
from collections import Counter
from copy import deepcopy
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ..library import digest
from ..reductions.study import read
from ..scheduling.environment import check
from ..scheduling.study import flatten
from ...integrals.audit import P
from .audit import run_checks
from .bounds import envelope
from .engine import GuardEngine, settings
from .environment import canonical, excluded, template
from .opportunity import lower_bound, matching
from .rules import Guards, Remedies
from .run import deploy
from .scheduler import Guarded
from .study import MAIN, OUT, design


class GuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mix = json.loads(gzip.decompress((OUT/'proofs.json.gz').read_bytes()))['mixed']
        cls.entries = cls.mix['entries']
        cls.rows = cls.mix['runs'][MAIN]
        cls.seed = read(OUT/'seed.json')['public']

    def test_matching_insufficient(self):
        matrix = [{0: 1, 1: 2}, {0: 2, 1: 4}]
        self.assertTrue(matching(matrix))
        self.assertEqual(lower_bound(matrix), 2)
        self.assertFalse(matching([{1: 1}, {1: 2}]))
        self.assertEqual(lower_bound([{0: 1}, {1: 3}]), 3)

    def test_modular_bound_only(self):
        self.assertEqual(lower_bound([{0: P}]), 1)
        self.assertEqual(lower_bound([{0: 1}, {0: 2}, {0: 3}]), 2)
        self.assertEqual(lower_bound([{}, {0: 2}, {0: 3}]), 1)
        self.assertEqual(lower_bound([{}, {}, {}]), 1)

    def test_guard_dag(self):
        book = Guards()
        cost = Counter()
        a = book.admit(4, 5, cost)
        b = book.admit(4, 2, cost)
        self.assertEqual(b['body']['parent'], a['key'])
        self.assertEqual(b['body']['positions'], [2, 5])
        self.assertIsNone(book.admit(4, 2, cost))
        self.assertEqual(Guards.load(book.export()).current(4), book.current(4))
        with self.assertRaises(ValueError):
            Guards.load(book.export()[::-1])
        with self.assertRaises(ValueError):
            book.admit(4, 33, cost)

    def test_remedy_validation(self):
        book = Remedies()
        k = digest('plan')
        book.learn(k, 5, (0, 1, 2), Counter())
        a = book.learn(k, 5, (1, 1, 2), Counter())
        self.assertEqual(Remedies.load(book.export()).propose(k, 5, Counter()), (a['key'], (1, 1, 2)))
        broken = book.export()
        broken[-1][1]['equation'][1] = 3
        with self.assertRaises(ValueError):
            Remedies.load(broken)

    def test_measured_substitution(self):
        a, b = self.rows[37]['attempt'], self.rows[120]['attempt']
        self.assertEqual(a['remedies'][0]['body']['equation'], [0, 0, 8])
        self.assertEqual(a['remedies'][0]['key'], b['probes'][0]['key'])
        self.assertTrue(b['probes'][0]['used'])
        self.assertEqual(b['steps'][-1][0], [0, 0, 8])
        self.assertEqual(len(b['steps']), 54)
        self.assertTrue(b['answer'])

    def test_no_label_leakage(self):
        case = self.entries[0]['case']
        self.assertEqual(Guarded().process(case),
                         Guarded().process(dict(case, slot=9, witness=[], panel=99)))

    def test_missing_is_not_dependent(self):
        swaps = [r['attempt'] for r in self.rows if r['attempt'] and
                 r['attempt']['edits'] and not r['attempt']['zeros']]
        self.assertTrue(swaps)
        self.assertTrue(all(t['answer'] is not None for t in swaps))

    def test_failed_proposal_retains_fallback(self):
        s = Guarded('patched_early')
        for e in self.entries[:19]:
            r = s.process(e['case'])
        self.assertTrue(any(not p['used'] for p in r['attempt']['probes']))
        self.assertEqual(check(self.entries[18]['case'], r), int(bool(r['answer'])))
        self.assertEqual(r, self.mix['runs']['patched_early'][18])

    def test_negative_requires_complete_tape(self):
        i, t = next((i, r['attempt']) for i, r in enumerate(self.rows)
                    if r['attempt'] and r['attempt']['zeros'] and not r['answer'])
        self.assertEqual(t['outcome'], 'full_rank')
        self.assertEqual(t['pivots'], 54 if self.entries[i]['case']['degree'] == 5 else 33)

    def test_bad_zero_proof(self):
        corrupt = deepcopy(self.rows[:38])
        corrupt[37]['attempt']['zeros'][0]['at'] = 0
        with self.assertRaises(ValueError):
            run_checks(self.entries[:38], corrupt, Counter())

    def test_bad_replacement(self):
        corrupt = deepcopy(self.rows[:38])
        corrupt[37]['attempt']['steps'][-1][0] = [50, 0, 0]
        with self.assertRaises(ValueError):
            run_checks(self.entries[:38], corrupt, Counter())

    def test_portable_transfer(self):
        doc = read(OUT/'example_catalog.json')
        self.assertEqual(deploy(doc, read(OUT/'case.json')), read(OUT/'solution.json'))
        doc['remedies'][0][1]['position'] = -1
        with self.assertRaises(ValueError):
            Guarded.load(doc)

    def test_wrong_cached_equation_is_harmless(self):
        s = Guarded.load(read(OUT/'example_catalog.json'))
        proposal = self.rows[120]['attempt']['probes'][0]
        s.remedies.items[proposal['key']]['equation'] = [80, 80, 80]
        case = self.entries[120]['case']
        r = s.process(case)
        self.assertFalse(r['attempt']['probes'][0]['used'])
        self.assertEqual(r['answer'], self.rows[120]['answer'])

    def test_source_and_template_split(self):
        self.assertEqual(read(OUT/'seed.json')['lock'], digest(design()))
        supports = {canonical(template(self.seed, e['panel'], e['family'])) for e in self.entries}
        self.assertEqual(len(supports), 24)
        self.assertFalse(supports & excluded())

    def test_accounting(self):
        bills = envelope(self.mix)
        self.assertEqual(bills['opportunities'], 44)
        self.assertEqual(bills['net'], 2761)

    def test_journal_restart_fork_and_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root/'trial'
            s = GuardEngine.start(path, settings(self.seed))
            s.step()
            self.assertEqual(flatten(s), self.rows[:40])
            with patch('research.recursive.persistent.scheduling.engine.commit', side_effect=OSError):
                with self.assertRaises(OSError):
                    s.step()
            self.assertEqual(s.status(), GuardEngine(path).status())
            alt = s.fork(root/'other', cut=['remedy', 38, '41'])
            self.assertEqual(len(s.scheduler.remedies.items)-1, len(alt.scheduler.remedies.items))
            self.assertNotEqual(s.head, alt.head)
            with self.assertRaises(ValueError):
                s.fork(root/'invalid', cut=['watch', 1, '42'])
            s.step()
            self.assertEqual(flatten(s), self.rows[:80])
            p = path/'00000002.json'
            p.write_bytes(p.read_bytes()+b' ')
            with self.assertRaises(ValueError):
                GuardEngine(path)


if __name__ == '__main__':
    unittest.main()
