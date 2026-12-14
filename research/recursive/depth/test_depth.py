"""Checks of the exact checker, accounting, finite bound and saved evidence."""
from copy import deepcopy
from functools import lru_cache
import unittest

from ..certificates.graph import Library, exhaustive
from ..scaling.policy import digest
from .audit import leaf, statement, native
from .bounds import bound
from .closure import catalogue, close, eligible, intervention, summarize
from .counterexample import analyze
from .descent import check_chain, chain, PILOT, scalar
from .run import OUT, archive, read, validate
from .symbolic import Diagram, Map, MAX_WIDTH


@lru_cache(None)
def evidence():
    return archive(OUT)


class CheckerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = catalogue()

    def setUp(self):
        self.d = Diagram()

    def test_all_leaf_fingerprints(self):
        for row in self.rows:
            k, f, r, t = row
            m = self.d.admit(*row)
            self.assertEqual(self.d.statement(m), statement(k, r, t, leaf(k, f)))
            self.assertEqual(self.d.shape(m), 'valid')
            self.d.check_identity(m)

    def test_boolean_reduction(self):
        x = self.d.table(1, 2)
        y = self.d.shift(x, 1)
        self.assertEqual(self.d.choose(x, y, y), y)
        self.assertEqual(self.d.choose(x, y, 0), self.d.choose(y, x, 0))
        self.assertEqual(self.d.node(0, y, y), y)
        with self.assertRaisesRegex(ValueError, 'variable order'):
            self.d.node(1, x, y)

    def test_bad_table(self):
        for f in (16, -1, True):
            with self.assertRaises(ValueError):
                self.d.table(2, f)
        with self.assertRaises(ValueError):
            self.d.admit(4, 0, 76, 4)

    def test_bad_pair(self):
        a, b = (self.d.admit(*self.rows[i]) for i in PILOT[:2])
        with self.assertRaisesRegex(ValueError, 'incompatible'):
            self.d.join(b, a)
        with self.assertRaisesRegex(ValueError, 'identity'):
            self.d.check_identity(Map(a.k, 30, a.t, a.h))

    def test_shape(self):
        self.assertEqual(self.d.shape(Map(4, 76, 4, self.d.table(4, 0xAAAA))), 'endpoint')
        with self.assertRaisesRegex(ValueError, 'normalization'):
            self.d.shape(Map(4, 76, 4, self.d.table(4, 1)))
        with self.assertRaisesRegex(ValueError, 'rule pair'):
            self.d.shape(Map(4, 4, 223, self.d.table(4, 6)))

    def test_width_stop(self):
        a = self.d.admit(*self.rows[353])
        b = self.d.admit(*self.rows[67])
        with self.assertRaisesRegex(ValueError, 'width limit'):
            self.d.join(Map(MAX_WIDTH, a.r, a.t, a.h), b)
        x = self.d.table(1, 2)
        far = self.d.shift(x, MAX_WIDTH-1)
        f = self.d.choose(x, self.d.choose(far, 0, 1), far)
        self.assertEqual(self.d.shape(Map(MAX_WIDTH, 76, 4, f)), 'valid')

    def test_pilot_matches_prior_kernel(self):
        ref = Library()
        x = y = None
        for i in PILOT:
            a = ref.admit(*self.rows[i])
            b = self.d.admit(*self.rows[i])
            x = ref.compose(x, a) if x is not None else a
            if y is not None:
                b, status = self.d.join(y, b)
                self.assertEqual(status, 'valid')
            y = b
            self.d.check_identity(y)
            exhaustive(ref[x])
            raw = int.from_bytes(ref[x].table, 'little')
            for j in range(1 << y.k):
                self.assertEqual(self.d.evaluate(y.h, j), (raw >> j) & 1)
        self.assertEqual(x, '516b53717f17ee748ab12769898b62ddc9d546d766eaf49719d1ad236245da9f')
        rec = chain(self.rows, PILOT)
        self.assertEqual(set(rec['outgoing'].values()), {'endpoint'})

    def test_independent_enumeration(self):
        import ctypes as ct
        a, b = [self.rows[i] for i in PILOT[:2]]
        buf = ct.create_string_buffer(128)
        self.assertEqual(native()(4, leaf(4, a[1]), 4, leaf(4, b[1]), 76, 200, buf), 0)
        self.assertEqual(native()(4, leaf(4, a[1]), 4, leaf(4, b[1]), 30, 200, buf), -3)


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.rows = [catalogue()[i] for i in PILOT]

    def test_no_silent_truncation(self):
        for opts, reason in [({'budget': 0}, 'budget'), ({'width': 4}, 'width')]:
            data, _ = close(self.rows, **opts)
            self.assertEqual(data['stop'], reason)
            self.assertEqual(data['waves'], [[]])

    def test_true_saturation(self):
        result, _ = close(self.rows[:2])
        self.assertEqual(result['stop'], 'closed')
        self.assertEqual(len(result['maps']), 3)
        self.assertEqual(result['waves'][-1], [])

    def test_both_parent_positions(self):
        d = Diagram()
        nodes = [d.admit(*row) for row in self.rows]
        for cut in range(len(nodes)):
            pairs = list(eligible(nodes, cut))
            self.assertEqual(len(pairs), len(set(pairs)))
            from ..codes.truth import REPS
            self.assertEqual(set(pairs), {(i, j) for i, a in enumerate(nodes)
                                          for j, b in enumerate(nodes)
                                          if max(i, j) >= cut and a.t == b.r
                                          and REPS[a.r] != REPS[b.t]})

    def test_control_exhaustion(self):
        recursive, _ = close(self.rows, budget=16)
        fixed, _ = close(self.rows, frozen=True)
        self.assertEqual(fixed['waves'], recursive['waves'][:1])
        self.assertEqual(fixed['stop'], 'frozen')
        self.assertEqual(fixed['maps'], recursive['maps'][:len(fixed['maps'])])

    def test_all_alternative_proofs(self):
        maps = [[2, 76, 4, 'a'], [3, 76, 4, 'b'], [2, 76, 200, 'c'],
                [2, 200, 4, 'd'], [4, 76, 4, 'e']]
        self.assertEqual(intervention(maps, {4: [(0, 1)]}, 4), [])
        self.assertEqual(intervention(maps, {4: [(0, 1), (2, 3)]}, 4), [[76, 4]])

    def test_duplicate_input(self):
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            close(self.rows[:1]*2)


class EvidenceTests(unittest.TestCase):
    def test_seals_and_scores(self):
        validate(OUT)
        report = read(OUT/'summary.json')
        self.assertEqual(digest(report), read(OUT/'receipt.json')['summary'])
        self.assertEqual(summarize(evidence(), 512), report['recursive'])
        self.assertEqual(report['recursive']['attempts'], 125000)

    def test_bound(self):
        s = read(OUT/'summary.json')['recursive']
        result = bound(evidence(), read(OUT/'audit.json'), s, 512)
        self.assertEqual((result['pairs'], result['families'], result['recoveries']), (220, 72, 65))

    def test_reject_incomplete_bound(self):
        audit = read(OUT/'audit.json')
        audit['waves'][2]['remaining'] = 1
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            bound(evidence(), audit, {}, 512)

    def test_flat_bridge(self):
        result = analyze(OUT)
        self.assertEqual(result, read(OUT/'counterexample.json'))
        self.assertEqual(result['whole']['pair'], [237, 4])
        self.assertEqual(result['whole']['words'], 4096)

    def test_all_prefixes(self):
        rows = catalogue()
        saved = read(OUT/'descent.json')['longest']
        self.assertEqual(check_chain(rows, saved['records']), 34)
        self.assertEqual(chain(rows, [r['leaf'] for r in saved['records']]), saved)
        self.assertEqual(len(saved['records'])-1, 10)

    def test_reject_corrupt_deep_witness(self):
        rows = catalogue()
        records = read(OUT/'descent.json')['longest']['records']
        for tag in ('triple', 'link', 'width'):
            changed = deepcopy(records)
            if tag == 'triple':
                changed[-1]['triples'][7] = 0
            if tag == 'link':
                changed[4]['leaf'] = changed[3]['leaf']
            if tag == 'width':
                changed[-1]['map'][0] -= 1
            with self.assertRaises(ValueError):
                check_chain(rows, changed)
        self.assertEqual(scalar(rows, [PILOT[0]], 0, 4), 0)


if __name__ == '__main__':
    unittest.main()
