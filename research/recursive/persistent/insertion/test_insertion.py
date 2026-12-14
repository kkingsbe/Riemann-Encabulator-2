"""Check exact displaced proposals, admission flow, selection and gate integrity."""
from collections import Counter
from random import Random
import unittest

from ..credit.search import FLAT, Search as Earlier
from ..language.environment import seed
from ..language.search import propose
from ..language.study import entries, read
from ..library import digest
from .search import ARMS, Search
from .study import OUT, design, fit, score


class InsertionTests(unittest.TestCase):
    def test_unchanged_baseline(self):
        old, new = Earlier('baseline', 'B'), Search('baseline', 'B')
        for _ in range(8):
            a, b = old.step(), new.step()
            for key in ('programs', 'pool', 'results', 'work'):
                self.assertEqual(a[key], b[key])

    def test_exact_proposals(self):
        for a in ARMS:
            s = Search('probe', a)
            for g in range(1, 9):
                pool = s.pool
                e = s.step()
                self.assertEqual(12*len(e['programs'])+6*len(e['scores']), 240)
                for j, (b, candidate) in enumerate(e['arms']):
                    key = seed(s.root, g, 'probe', j)
                    self.assertEqual(b, propose(pool, FLAT, 'B', Random(key), Counter()))
                    parent = Random(key).choice(pool)
                    call = s.lib.expand([e['used']])
                    self.assertIn(candidate, [(parent[:i]+call+parent[i:])[:16]
                        for i in range(min(len(parent), 16-len(call))+1)])
                    if a == 'D':
                        x, y = e['scores'][2*j:2*j+2]
                        self.assertEqual(e['picks'][j], int(len(y['hits']) > len(x['hits'])))
                    else:
                        self.assertEqual(e['picks'][j], 1)

    def test_live_treatment_and_audit(self):
        f = fit('smoke', 'development')
        evidence = score(f, 'testing', 'development')
        self.assertEqual(len(evidence['follow']), 8)
        self.assertTrue(any(sum(e['picks']) for e in f['arms']['D']['events']))
        self.assertEqual(f['arms']['B']['events'][0]['programs'], f['arms']['D']['events'][0]['programs'])

    def test_legal_paths(self):
        for r in entries(OUT/'opportunity/fit.jsonl.gz'):
            self.assertEqual(set(p['mask'] for p in r['paths']), set(range(16)))
            self.assertEqual(r['paths'][-1]['champion'], r['arms']['M']['snapshots'][0])

    def test_gate(self):
        self.assertEqual(read(OUT/'lock.json'), design())
        s = read(OUT/'opportunity/summary.json')
        self.assertEqual(digest(s), read(OUT/'decision.json')['result'])
        self.assertFalse(s['passed'])
        self.assertFalse((OUT/'development').exists())
        self.assertFalse((OUT/'assessment').exists())
