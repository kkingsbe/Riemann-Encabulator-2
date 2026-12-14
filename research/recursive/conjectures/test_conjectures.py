"""Study 8H-B tests, including corrupt proof, countermodel and budget controls."""
from copy import deepcopy
from functools import lru_cache
import unittest

import numpy as np

from .audit import bill, half, inspect
from .domain import (DEV, OUT, REPS, anchors, assessment, development, inventory, leaves,
                     read, rule_path, select)
from .evidence import measure, unpack
from .induce import FULL, countermodel, induce, refine
from .limit import common_edges, realizations
from .policy import PROGRAMS, Panel, arms, legal, mask_pass
from .proof import certify, check_words, supports
from .run import digest, evidence, validate, verdict


@lru_cache(None)
def model():
    return read(OUT/'fit.json')


@lru_cache(None)
def train():
    return evidence(OUT/'development.json.gz')


class Populations(unittest.TestCase):
    def test_partition(self):
        seen = {REPS[x] for p in development() for x in rule_path(p)}
        self.assertEqual(seen, DEV)
        for panel in inventory().values():
            self.assertFalse(DEV.intersection(panel['sources']))

    def test_bridge(self):
        path, _ = anchors()
        self.assertEqual(rule_path(path), (237, 223, 200, 4))
        values = measure([path])
        self.assertEqual(values['paths'][0][4], 0)
        d = unpack(values)
        self.assertEqual(d[path[:2]].pending, ['coverage'])
        self.assertEqual(d[path[1:]].pending, ['classes'])

    def test_legacy_failures(self):
        part = unpack(train())
        _, misses = anchors()
        self.assertEqual(len(misses), 14)
        for i, j, e in misses:
            v = part[i, j]
            if e < 8:
                self.assertFalse(v.triples & (1 << e))
            else:
                self.assertFalse(v.low if e == 8 else v.high)

    def test_unrank(self):
        blocks = [([2, 5], [3], [4, 6]), ([9], [10, 11], [1, 2])]
        from itertools import product
        all_paths = [x for b in blocks for x in product(*b)]
        self.assertEqual(list(select(blocks, [0, 3, 5, 7])), [all_paths[i] for i in (0, 3, 5, 7)])
        with self.assertRaises(ValueError):
            list(select(blocks, [8]))

    def test_new_orders(self):
        a = assessment(16, 'a')
        self.assertEqual(len(a), 14100)
        self.assertEqual(a, assessment(16, 'a'))
        self.assertNotEqual(a, assessment(16, 'b'))
        self.assertTrue(all(REPS[rule_path(p)[0]] not in DEV for p in a))

    def test_bad_alignment(self):
        with self.assertRaisesRegex(ValueError, 'alignment'):
            rule_path([0, 0, 0])


class ProofTests(unittest.TestCase):
    def test_minimal_refinement(self):
        self.assertEqual(refine([1, 2], 6), [2, 5])
        self.assertEqual(refine([1], 1), [1])
        with self.assertRaises(ValueError):
            refine([1], 0)

    def test_two_independent_solvers(self):
        for side in ('prefix', 'suffix'):
            exact = supports(side)
            for test in [1, 2, 8, 64, 128, 0x5555, 0x8200, FULL]:
                example = countermodel(side, test)
                self.assertEqual(example is None, all(test & m for m in exact))
                if example is not None:
                    self.assertIn(example, exact)
                    self.assertEqual(example & test, 0)

    def test_invalid_claims(self):
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            check_words('prefix', [1 << 15])
        with self.assertRaisesRegex(ValueError, 'nonminimal'):
            check_words('suffix', [FULL])
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            check_words('suffix', [1])
        with self.assertRaisesRegex(ValueError, 'bad clause'):
            check_words('prefix', [0])

    def test_counterexamples(self):
        data = train()
        halves = unpack(data)
        positives = {tuple(row[:3]) for row in data['paths'] if row[4] == 0}
        for j, side in enumerate(('prefix', 'suffix')):
            for rec in model()['laws'][side]['history']:
                self.assertTrue(all(not v & rec['support'] for v in rec['refuted']))
                if rec['kind'] == 'concrete':
                    p = tuple(rec['path'])
                    self.assertIn(p, positives)
                    self.assertEqual(halves[p[j:j+2]].words, rec['support'])
                else:
                    self.assertIn(rec['support'], supports(side))

    def test_reconstruct(self):
        fit = model()
        self.assertEqual(induce(train()), fit['laws'])
        self.assertEqual(certify(fit['laws']), fit['proofs'])
        self.assertEqual([fit['proofs'][s]['words']['minimal'] for s in ('prefix','suffix')], [13,17])

    def test_dont_trust_success_on_training(self):
        fit = model()
        self.assertFalse(legal(['PT'], fit['proofs']))
        self.assertTrue(legal(['SE','PE','ST'], fit['proofs']))
        self.assertFalse(mask_pass(53727, fit['laws']['prefix']['empirical']))
        self.assertTrue(mask_pass(53727, fit['laws']['prefix']['proven']))

    def test_remove_admission_rule(self):
        fit = deepcopy(model())
        fit['laws']['suffix']['atoms'].remove('coverage')
        self.assertFalse(legal(['ST'], certify(fit['laws'])))

    def test_family_corollary(self):
        p = deepcopy(model()['proofs'])
        abstract = realizations(p)
        self.assertTrue(abstract)
        self.assertEqual(common_edges(labels for labels, flags in abstract), [0])
        del p['suffix']['rules']['coverage']
        self.assertEqual(common_edges(labels for labels, flags in realizations(p)), [])


class Deployment(unittest.TestCase):
    def test_policy_count(self):
        self.assertEqual(len(set(PROGRAMS)), 105)
        fit = model()
        self.assertEqual(fit['with_proofs']['best'], fit['without_proofs']['best'])
        self.assertEqual(fit['with_proofs']['scored_rows'], 17188*105)

    def test_all_programs_priced(self):
        fit = model()
        base = train()
        part = unpack(base)
        subset = dict(paths=base['paths'][::471], partials=base['partials'])
        panel = Panel(subset, fit['laws'])
        for prog in [*PROGRAMS, 'strict']:
            charge, alive = panel.simulate(prog, fit['laws'])
            for index, (i,j,c,k,z,_) in enumerate(panel.rows):
                self.assertEqual((int(charge[index]), bool(alive[index])),
                                 bill(prog, 'proven', fit['laws'], (part[i,j], part[j,c]), k, z))

    def test_both_groupings(self):
        path = anchors()[0]
        a = measure([path])
        for i, j, *rest in a['partials']:
            self.assertEqual(half(leaves()[i], leaves()[j]), unpack(a)[i,j])
        inspect(a, [path], model(), None, None)
        a['paths'][0][5] = 'bad'
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            inspect(a, [path], model(), None, None)

    def test_label_blind_guards(self):
        data = deepcopy(train())
        before = Panel(data, model()['laws'])
        for row in data['paths']:
            row[4] = (row[4]+1)%3
        after = Panel(data, model()['laws'])
        for prog, source in arms(model()).values():
            a = before.simulate(prog, model()['laws'], source)[1]
            b = after.simulate(prog, model()['laws'], source)[1]
            np.testing.assert_array_equal(a, b)

    def test_archived_provenance(self):
        fit = model()
        report = read(OUT/'summary.json')
        self.assertEqual(validate(OUT), fit['design'])
        self.assertEqual(digest(fit), report['ticket']['fit'])
        self.assertEqual(digest(train()), fit['development'])
        for key, panel in report['panels'].items():
            self.assertEqual(digest(evidence(OUT/(key+'.json.gz'))), panel['graph'])
        self.assertEqual(digest(report), read(OUT/'timing.json')['summary'])
        self.assertEqual(verdict(report['panels']), report['decision'])

    def test_claim_scope(self):
        s = read(OUT/'summary.json')['decision']
        self.assertTrue(s['enabled'] and s['retained'] and s['work_margin'])
        self.assertFalse(s['superior_to']['empirical'] or s['superior_to']['fixed'])
        self.assertEqual(read(OUT/'limit.json')['absent_from_original'], [])


if __name__ == '__main__':
    unittest.main()
