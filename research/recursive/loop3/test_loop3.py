"""Application checks and regression tests for the frozen public run."""
import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ..persistent.engine import Engine
from ..persistent.library import Library, digest
from .audit import min_depth, split_masks, work_floor
from .bank import OLD, canonical, panel_data, selected, template
from .bound import analyze, measure_tree, optimum
from .domain import Polynomial, SPEC, certificate, deploy, measure, verify_answer
from .run import main, open_run
from .study import OUT, config, design, read


class MathematicalChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = list(panel_data('test', 1))
        cls.rows = [measure(e)['row'] for e in cls.entries[::5]]

    def test_support_disjoint(self):
        keys = {canonical(template('test', i, j)) for i in range(1, 13) for j in range(4)}
        self.assertEqual(len(keys), 48)
        self.assertFalse(keys & OLD)

    def test_sampling_without_outcomes(self):
        rows = list(panel_data('test', 1, 2))
        self.assertEqual(rows, [e for e in self.entries if e['slot'] in
                                selected('test', 1, e['family'], 2)])
        self.assertEqual(len(rows), 8)

    def test_certificates(self):
        for i in (0, 8):
            item = self.entries[i]
            cert = certificate(item['case'])
            self.assertEqual(cert[2], int(i == 0))
            verify_answer(cert, dict(answer=item['witness'] or []))
            with self.assertRaises(ValueError):
                verify_answer(cert, dict(answer=[] if i == 0 else [[0, 0, 0, 1]]))

    def test_reject_modified_witness(self):
        case = self.entries[0]
        forged = [t[:] for t in case['witness']]
        forged[0][-1] += 1
        with self.assertRaises(ValueError):
            verify_answer(certificate(case['case']), dict(answer=forged))

    def test_deploy_all_atoms(self):
        lib = Library(SPEC)
        for key in lib.atoms.values():
            for i in (2, 9):
                r = deploy(lib, key, self.entries[i]['case'])
                self.assertEqual(r['decisions'], 0)
                self.assertEqual(bool(r['answer']), i == 2)

    def test_arbitrary_depth_bound(self):
        report = analyze(self.rows)
        self.assertLessEqual(report['perfect'], report['optimum']['work'])
        self.assertLessEqual(report['optimum']['work'], report['reference']['work'])
        self.assertEqual(work_floor(self.rows), report['optimum']['work'])
        self.assertEqual(measure_tree(report['optimum']['tree'], self.rows)['work'],
                         report['optimum']['work'])

    def test_indistinguishable_examples(self):
        a = self.rows[0]
        rows = [a, dict(a, costs={k: 1 if k == 'cancel' else 100000 for k in SPEC['atoms']})]
        best = optimum(rows)
        self.assertIsInstance(best['tree'], str)
        self.assertEqual(best['states'], 1)

    def test_xor_depth(self):
        self.assertEqual(min_depth([3, 5], ['a', 'b', 'b', 'a']), 2)
        self.assertEqual(min_depth([3, 5], ['a']*4), 0)
        self.assertEqual(min_depth(split_masks(self.rows),
                                   [r['features']['quartic'] for r in self.rows]), 1)


class Study(unittest.TestCase):
    def test_code_and_gates(self):
        self.assertEqual(read(OUT/'lock.json'), design())
        self.assertEqual(digest(design()), read(OUT/'seed.json')['lock'])
        pilot = read(OUT/'pilot.json')
        self.assertEqual(pilot['fields'], 480)
        self.assertFalse(pilot['gate']['eligible'])
        self.assertGreater(pilot['gate']['minimum_search'], pilot['gate']['maximum_startup'])

    def test_continuation_and_proof_binding(self):
        e = open_run(OUT/'journal')
        report = read(OUT/'summary.json')
        self.assertEqual(e.head, report['restored'])
        self.assertEqual(e.status(), report['arms']['recursive']['status'])
        self.assertEqual(e.history[-1]['best']['key'], read(OUT/'winner.json')['root'])
        self.assertEqual(report['winner'], digest(read(OUT/'winner.json')))
        self.assertEqual(read(OUT/'audit.json')['summary'], digest(report))
        self.assertEqual(e.history[0]['observations'], digest(Polynomial().observe(1, e.config['seed'])))

    def test_portable_solving(self):
        doc = read(OUT/'winner.json')
        lib = Library.load(SPEC, doc)
        self.assertEqual(deploy(lib, doc['root'], read(OUT/'case.json')), read(OUT/'deployment.json')[0])

    def test_cli_round_trip(self):
        with TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as output:
            run, export = str(Path(tmp)/'run'), str(Path(tmp)/'best.json')
            main(['start', run, '--sample', '1', '--seed', 'test', '--proposals', '30'])
            main(['resume', run])
            main(['verify', run])
            main(['export', run, export])
            main(['solve', export, str(OUT/'case.json')])
            rows = [json.loads(s) for s in output.getvalue().splitlines()]
            self.assertEqual(rows[-2]['generations'], 2)
            self.assertTrue(rows[-1]['answer'])
            self.assertEqual(len(open_run(Path(run)).history), 2)

    def test_incompatible_sampling(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'new'
            Engine.start(path, Polynomial(), config('trial'))
            with self.assertRaises(ValueError):
                Engine(path, Polynomial(10))
