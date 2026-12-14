import json
import tempfile
import unittest
from copy import deepcopy
from itertools import combinations, product
from pathlib import Path

from . import checker, search
from .audit import brute
from .core import G, INF, MAX, Cutoff, Meter, challenge, problem
from .engine import (advance, certify, checkpoint, deploy, empty, join,
                     restart, unpack, values)
from .trial import events, intervene, lineage
from ..library import digest


class TestDiscovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = problem('unit', 'offsets')
        cls.full = events(cls.p, 'full')
        cls.books = lineage(cls.p, cls.full)
        cls.a, cls.b, cls.c = cls.books[1:]

    def test_small_independent_cartesian_product(self):
        forbidden = set(map(tuple, self.p))
        minima = [INF]*36
        for gaps in product(range(1, 7), repeat=5):
            pts = [sum(gaps[:i]) for i in range(6)]
            if not any((b-a, c-a) in forbidden for a, b, c in combinations(pts, 3)):
                idx = (gaps[0]-1)*6+gaps[1]-1
                minima[idx] = min(minima[idx], pts[-1])
        self.assertEqual(minima, values(self.a)[2][1])

    def test_ap_required(self):
        with self.assertRaises(ValueError):
            empty([[1, 2]])

    def test_untrusted_witness(self):
        book = deepcopy(self.a)
        book['rules'][1]['cells'][1][1][1] = 0
        with self.assertRaises(ValueError):
            certify(book)

    def test_fake_infinity_both_verifiers(self):
        book = deepcopy(self.a)
        book['rules'][0]['cells'][1] = [INF, None]
        with self.assertRaisesRegex(ValueError, 'cheaper'):
            certify(book)
        with self.assertRaisesRegex(ValueError, 'smaller'):
            brute(self.p, [], unpack(book))

    def test_nonminimal_valid_witness(self):
        book = deepcopy(self.a)
        book['rules'][0]['cells'][1] = [5, [0, 1, 3, 5]]
        # This one also contains the progression 1,3,5.
        with self.assertRaisesRegex(ValueError, 'forbidden'):
            certify(book)
        book['rules'][0]['cells'][1] = [7, [0, 1, 3, 7]]
        with self.assertRaisesRegex(ValueError, 'cheaper'):
            certify(book)

    def test_disallow_circular_proof(self):
        book = deepcopy(self.a)
        book['rules'].reverse()
        with self.assertRaises(ValueError):
            certify(book)

    def test_move_and_scope(self):
        code = search.program(unpack(self.a), 8, 'full', Meter())
        row = unpack(self.a)[7]
        self.assertEqual(dict((d, p) for p, d in code[6, 1]),
                         {i+1: x[0]-1 for i, x in enumerate(row[:G]) if x[0] != INF})
        with self.assertRaises(ValueError):
            deploy(self.a, ([[i, 2*i] for i in range(1, MAX*G//2+1)], []))
        with self.assertRaises(ValueError):
            join(self.b, self.full[1])

    def test_fresh_cannot_be_a_global_rule(self):
        t = challenge(self.p, 'check')
        response = deploy(self.a, t, lengths=(8,))
        with self.assertRaises(ValueError):
            join(self.a, response)
        with self.assertRaises(ValueError):
            certify(response['output'])

    def test_controls_identical_answers(self):
        for mode in ('basic', 'first', 'flat', 'direct', 'sorted', 'rank', 'universal', 'span'):
            ev = events(self.p, mode)
            self.assertEqual(values(self.c), values(lineage(self.p, ev)[-1]))

    def test_one_unit_cutoff_is_real(self):
        limit = self.full[1]['cost']['total']
        self.assertEqual(advance(self.a, 1, limit=limit), self.full[1])
        with self.assertRaises(Cutoff):
            advance(self.a, 1, limit=limit-1)

    def test_removal_does_not_read_descendants(self):
        for i in range(2):
            trials = intervene(self.p, self.full, i)
            self.assertEqual(trials['restore'], self.full[i+1:])
            self.assertEqual(trials['repair'], self.full[i:])
            self.assertEqual(trials['skip'][0]['parent'], digest(self.books[i]))
            self.assertNotEqual(trials['skip'][0]['cost'], trials['restore'][0]['cost'])

    def test_restart_rejects_rehashed_changes(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'history'
            checkpoint(path, self.p, self.full)
            self.assertEqual(restart(path), self.c)
            file = path/'00000003.json'
            doc = json.loads(file.read_bytes())
            doc['body']['data']['cost']['total'] -= 1
            doc['hash'] = digest(doc['body'])
            from ..library import encode
            file.write_bytes(encode(doc))
            with self.assertRaisesRegex(ValueError, 'deterministic'):
                restart(path)

    def test_forward_disjoint_rows(self):
        a = deploy(self.c, challenge(self.p, 'fresh'))
        self.assertEqual([k for k, _ in values(a['output'])], [12, 13])
        self.assertTrue(certify(self.c) > 0)


if __name__ == '__main__':
    unittest.main()
