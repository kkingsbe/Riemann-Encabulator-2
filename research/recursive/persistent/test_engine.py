"""A small, independent four-action domain exercises the general learning loop."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from .engine import Engine, records, settings
from .library import Library, digest, encode
from .search import evaluate, permutation, proposals


class Fixture:
    spec = dict(type='fixture-v1', atoms=list('abcd'), tests=['left', 'odd'])
    version = 'fixture-1'

    def observe(self, index, seed):
        return [dict(features=dict(left=i < 2, odd=bool(i % 2)), inspect=1,
                     positive=True, cap=50, costs={k: 20 if k == best else 200 for k in 'abcd'})
                for i, best in enumerate('abcd')]


class Methods(unittest.TestCase):
    def setUp(self):
        self.lib = Library(Fixture.spec)

    def compose(self, flag, a, b):
        node = self.lib.binary(flag, a, b)
        return self.lib.admit(digest(node), node)

    def test_arbitrary_parents(self):
        a, b, c, d = self.lib.atoms.values()
        x = self.compose('odd', b, a)
        y = self.compose('odd', d, c)
        z = self.compose('left', x, y)
        self.assertEqual(self.lib.sizes[z], 7)
        archive = self.lib.export(z)
        fresh = Library.load(Fixture.spec, archive)
        self.assertEqual(evaluate(fresh, z, Fixture().observe(1, 'x')), dict(work=92, solves=4))
        self.assertEqual(fresh.withdraw(x), [x, z])
        self.assertIn(y, fresh.records)
        self.assertIn(z, self.lib.records)

    def test_refuse_cross_type_and_corruption(self):
        a, b, *_ = self.lib.atoms.values()
        z = self.compose('odd', b, a)
        archive = self.lib.export(z)
        with self.assertRaises(ValueError):
            Library.load(dict(Fixture.spec, type='other'), archive)
        archive['nodes'][0][1]['parents'].reverse()
        with self.assertRaises(ValueError):
            Library.load(Fixture.spec, archive)
        self.assertEqual(self.lib.route(z, dict(odd=False))[0], 'a')

    def test_unknown_or_repeated_parent(self):
        a, *_ = self.lib.atoms.values()
        for name, key in [('odd', 'bad'), ('left', a), ('execute', a)]:
            with self.assertRaises(ValueError):
                self.lib.binary(name, a, key)
        with self.assertRaises(ValueError):
            self.lib.withdraw(a)

    def test_missing_dependency(self):
        a, b, c, _ = self.lib.atoms.values()
        x = self.compose('odd', b, a)
        y = self.compose('left', x, c)
        doc = self.lib.export(y)
        del doc['nodes'][0]
        with self.assertRaises(ValueError):
            Library.load(Fixture.spec, doc)

    def test_flags_must_be_boolean(self):
        a, b, *_ = self.lib.atoms.values()
        root = self.compose('left', a, b)
        with self.assertRaises(ValueError):
            self.lib.route(root, dict(left=1))

    def test_permutation(self):
        self.assertEqual(sorted(permutation(30, 50, 'a')), list(range(30)))
        self.assertEqual(len(set(permutation(10**12, 7, 'b'))), 7)

    def test_size_and_draw_caps(self):
        self.assertFalse(list(proposals(self.lib, 'a', 20, 2, 'recursive')))
        self.assertEqual(len(list(proposals(self.lib, 'a', 7, 3, 'recursive'))), 7)


class Persistence(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.path = self.base/'original'
        self.config = settings('sample', proposals=500, nodes=31, keep=12)
        self.engine = Engine.start(self.path, Fixture(), self.config)

    def test_actual_recursive_discovery(self):
        one, two = self.engine.run(2)
        self.assertEqual((one['best']['solves'], two['best']['solves']), (2, 4))
        best = self.engine.lib.records[two['best']['key']]
        self.assertTrue(all(self.engine.lib.records[k]['parents'] for k in best['parents']))
        flat = self.engine.fork(self.base/'flat', arm='flat')
        self.assertEqual(flat.history[1]['best']['solves'], 2)

    def test_restart_and_restoration(self):
        self.engine.step()
        fresh = Engine(self.path, Fixture(), verify=True)
        list(fresh.run(7))
        restored = fresh.fork(self.base/'restored')
        self.assertEqual(fresh.status(), restored.status())
        self.assertEqual(fresh.history, restored.history)
        self.assertEqual(len(list(records(self.path))), 9)

    def test_real_intervention(self):
        events = list(self.engine.run(3))
        first = events[0]['admitted'][0]['key']
        alt = self.engine.fork(self.base/'cut', cut=[1, first])
        self.assertEqual(alt.history[0]['withdrawn'], first)
        self.assertNotEqual(alt.history[1]['proposals'], events[1]['proposals'])
        self.assertNotEqual(alt.head, self.engine.head)
        self.assertEqual(Engine(alt.path, Fixture(), verify=True).head, alt.head)

    def test_interrupted_write_and_stale_writer(self):
        stale = Engine(self.path, Fixture())
        (self.path/'pending.tmp').write_bytes(b'partial')
        self.engine.step()
        with self.assertRaises(FileExistsError):
            stale.step()
        self.assertEqual(len(stale.history), 0)
        self.assertEqual(Engine(self.path, Fixture()).head, self.engine.head)

    def test_failed_verification_never_commits(self):
        self.engine.domain.observe = lambda i, s: []
        with self.assertRaises(ValueError):
            self.engine.step()
        self.assertEqual(Engine(self.path, Fixture()).history, [])

    def test_corrupt_link(self):
        self.engine.step()
        path = self.path/'00000001.json'
        path.write_bytes(path.read_bytes().replace(b'"count":4', b'"count":5'))
        with self.assertRaises(ValueError):
            Engine(self.path, Fixture())

    def test_forged_admission_with_updated_hash(self):
        self.engine.step()
        path = self.path/'00000001.json'
        data = json.loads(path.read_bytes())
        data['body']['data']['event']['admitted'] = []
        data['hash'] = digest(data['body'])
        path.write_bytes(encode(data))
        with self.assertRaises(ValueError):
            Engine(self.path, Fixture())

    def test_gap(self):
        list(self.engine.run(2))
        (self.path/'00000001.json').rename(self.path/'missing')
        with self.assertRaises(ValueError):
            Engine(self.path, Fixture())

    def test_source_drift(self):
        domain = Fixture()
        domain.version = 'new'
        with self.assertRaises(ValueError):
            Engine(self.path, domain)

    def test_limits_and_create_only(self):
        with self.assertRaises(FileExistsError):
            Engine.start(self.path, Fixture(), self.config)
        with self.assertRaises(ValueError):
            settings('test', keep=0)
        with self.assertRaises(ValueError):
            list(self.engine.run(0))
