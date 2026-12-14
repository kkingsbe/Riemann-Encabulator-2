"""Small proof-kernel, tamper, restoration and native accounting checks."""
from dataclasses import replace
import gzip
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from ..economy.domain import row
from ..economy.reference import output
from ..residual.native import execute as old_engine
from ..scaling.policy import canonical
from .audit import Meter
from .domain import banks
from .graph import exhaustive, Library, SCHEMA
from .native import ARMS, execute, FIELDS, HERE, prepare
from .run import load, sources


def sample():
    laws,pools = banks()
    trials = {}
    for pair,choices in pools['ten'].items():
        for z in choices[:8]:
            defect,_ = output(*row(laws,z))
            category = 'end' if defect&768 else 'triple' if defect else 'hit'
            trials.setdefault(category,(pair,z))
            if len(trials)==3:
                return trials
    raise AssertionError('test fixtures unavailable')


class Certificates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = sample()
        cls.laws = banks()[0]

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dest = Path(tmp.name)/'snapshot.gz'
        self.lib = Library()
        self.pair,self.z = self.cases['hit']
        self.a,self.b = (self.lib.admit(*self.laws[i]) for i in self.z)
        self.child = self.lib.compose(self.a,self.b)

    def test_exact_table(self):
        c = self.lib[self.child]
        loss,raw = output(*row(self.laws,self.z))
        self.assertEqual((loss,raw),(0,c.table.hex()))
        self.assertEqual((c.r,c.t),self.pair)
        exhaustive(c)
        self.assertEqual(self.lib.compose(self.a,self.b),self.child)
        self.assertEqual(len(self.lib),3)

    def test_leaf_requires_identity(self):
        k,f,r,t = self.laws[self.z[0]]
        with self.assertRaises(ValueError):
            self.lib.admit(k,f,r,t^1)
        with self.assertRaises(ValueError):
            self.lib.admit(k,f|1,r,t)
        with self.assertRaises(ValueError):
            self.lib.admit(k,f,r,r)

    def test_incompatible(self):
        with self.assertRaisesRegex(ValueError,'middle'):
            self.lib.compose(self.b,self.a)
        with self.assertRaisesRegex(ValueError,'missing premise'):
            self.lib.compose(self.a,'absent')

    def test_identity_alone_does_not_accept(self):
        for k,msg in [('end','inactive endpoint'),('triple','missing output triple')]:
            _,z = self.cases[k]
            ids = [self.lib.admit(*self.laws[i]) for i in z]
            with self.assertRaisesRegex(ValueError,msg):
                self.lib.compose(*ids)

    def test_roundtrip_and_revocation(self):
        original = self.lib.save(self.dest)
        restored = Library.load(self.dest,original,full=True)
        self.assertEqual(list(restored),list(self.lib))
        self.assertEqual(restored.ancestors(self.child),[self.a,self.b,self.child])
        pruned = restored.without([self.a])
        self.assertEqual(list(pruned),[self.b])
        with self.assertRaises(ValueError):
            pruned.compose(self.a,self.b)
        self.assertEqual(pruned.admit(*self.laws[self.z[0]]),self.a)
        self.assertEqual(pruned.compose(self.a,self.b),self.child)
        with self.assertRaises(FileExistsError):
            self.lib.save(self.dest)
        with self.assertRaisesRegex(ValueError,'root'):
            Library.load(self.dest,'stale')

    def test_forged_child_even_when_rehashed(self):
        node = self.lib[self.child]
        corrupted = bytes([node.table[0]^2])+node.table[1:]
        false = replace(node,table=corrupted)
        body = b''.join(canonical(x.record()) for x in [self.lib[self.a],self.lib[self.b],false])
        with gzip.open(self.dest,'wb') as f:
            f.write(body+canonical(dict(schema=SCHEMA,entries=3,digest=sha256(body).hexdigest())))
        with self.assertRaisesRegex(ValueError,'mismatch'):
            Library.load(self.dest)

    def test_unknown_rule_and_bad_topology(self):
        for obj in (replace(self.lib[self.a],rule='trust-me'),self.lib[self.child]):
            with gzip.open(self.dest,'wb') as f:
                f.write(canonical(obj.record()))
            with self.assertRaises(ValueError):
                Library.load(self.dest)

    def test_duplicate_and_truncated(self):
        data = canonical(self.lib[self.a].record())
        for content in (data,data+data):
            with gzip.open(self.dest,'wb') as f:
                f.write(content)
            with self.assertRaises(ValueError):
                Library.load(self.dest)

    def test_native_base_and_costs(self):
        items = [self.laws[i] for i in self.z]
        self.dest.write_bytes(self.lib.compile([self.a,self.b]))
        spec = self.dest,sha256(self.dest.read_bytes()).hexdigest()
        batch = prepare([(self.pair,[(0,1)])]*2,items)
        raw,_,offsets = batch
        prior,counts = old_engine(raw,offsets,'bounded',[0]*15)
        results = {}
        for arm in ARMS:
            log,stats,work,ns = execute(batch,arm,spec)
            self.assertTrue(np.array_equal(log,prior))
            results[arm] = dict(zip(FIELDS,stats[-1].tolist()))
            self.assertEqual(results[arm]['built'],1 if arm in ('memo','combined') else 2)
        self.assertEqual(counts[-1,0],results['direct']['work'])
        self.assertEqual(results['reuse']['admitted'],2)
        self.assertEqual(results['fresh']['admitted'],4)
        full = Meter(items)
        for _ in range(2):
            full.add((0,1),0)
        for a in ('reuse','removed','fresh'):
            full.check(a,results[a],results['direct']['work'])

    def test_projection_drift_and_substitution(self):
        items = [self.laws[i] for i in self.z]
        batch = prepare([(self.pair,[(0,1)])],items)
        payload = self.lib.compile([self.a,self.b])
        self.dest.write_bytes(payload)
        with self.assertRaisesRegex(ValueError,'projection'):
            execute(batch,'reuse',(self.dest,'bad'))
        # Consistent new seal, but bind to the wrong pair or wrong middle.
        for raw in (payload[32:]+payload[:32],payload[:24]+bytes(8)+payload[32:],
                    payload[:32],bytes(64)):
            self.dest.write_bytes(raw)
            with self.assertRaisesRegex(ValueError,'premise'):
                execute(batch,'reuse',(self.dest,sha256(raw).hexdigest()))

    def test_false_root_with_consistent_middle(self):
        payload = bytearray(self.lib.compile([self.a,self.b]))
        payload[24:32] = payload[48:56] = (90).to_bytes(8,'little')
        self.dest.write_bytes(payload)
        batch = prepare([(self.pair,[(0,1)])],[self.laws[i] for i in self.z])
        with self.assertRaisesRegex(ValueError,'premise'):
            execute(batch,'reuse',(self.dest,sha256(payload).hexdigest()))

    def test_answer_cache_does_not_alias(self):
        batch = prepare([(self.pair,[self.z])]*2,self.laws)
        batch[0][1,1] ^= np.uint64(2)
        with self.assertRaises(ValueError):
            execute(batch,'memo',None)

    def test_bad_offsets(self):
        rows,ids,idx = prepare([(self.pair,[self.z])],self.laws)
        with self.assertRaises(ValueError):
            execute((rows,ids,idx*0),'direct',None)
        with self.assertRaises(ValueError):
            execute((rows,ids[:0],idx),'direct',None)

    def test_source_lock(self):
        self.assertEqual(sources(),load(HERE/'results/lock.json'))

    def test_chain(self):
        path = HERE/'results'
        info = load(path/'library.json')['example']
        graph = Library.load(path/'chain.jsonl.gz',info['root'],full=True)
        self.assertEqual(graph.ancestors(info['descendant']),info['closure'])
        self.assertNotIn(info['descendant'],graph.without([info['removed']]))
        self.assertIn(info['child'],graph[info['descendant']].parents)

    def test_performance_decision(self):
        z = load(HERE/'results/summary.json')
        self.assertEqual(z['required'],12)
        self.assertEqual(z['performance'],z['passed']==z['required'])
        for p in ('ten','eleven'):
            self.assertEqual(z[p]['hits'],z[p]['reuse']['inherited'])
            self.assertEqual(z[p]['hits'],z[p]['direct']['full'])
            self.assertEqual(z[p]['memo']['cache_hits'],z[p]['combined']['cache_hits'])
            self.assertEqual(z[p]['removed']['inherited'],0)

    def test_scope_of_previous_finite_bound(self):
        data = load(HERE/'results/counterexamples.json')
        self.assertEqual(data['minimum'],[3,2,6,0])
        self.assertEqual(data['fixed_misses'],14)
        for example in data['examples']:
            args = row(self.laws,example['indices'])
            mask,table = output(*args)
            self.assertTrue(mask & (1<<example['event']))
            k = len(example['words'])
            self.assertGreater(k,2 if example['event']>=8 else 4)

    def test_ledger_counts(self):
        data = load(HERE/'results/audit.json')
        lib = load(HERE/'results/library.json')
        hits = sum(count for rows in data['children'].values() for a,b,count in rows)
        self.assertEqual(lib['uses'],hits)
        self.assertEqual(lib['nodes'],lib['base_count']+lib['children'])
        self.assertEqual(lib['children'],sum(map(len,data['children'].values())))
        for name,block in data['counts'].items():
            self.assertEqual(block['hits'],sum(n for a,b,n in data['children'][name]))
            self.assertEqual(block['visits'],block['screened']+block['proof_applications'])
