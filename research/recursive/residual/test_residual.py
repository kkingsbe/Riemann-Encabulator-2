"""Proof, receipt, isolation and scoring regression tests."""
from copy import deepcopy
from functools import lru_cache
import gzip
import json
import unittest

import numpy as np

from ..economy.domain import row
from ..economy.native import array
from ..scaling.policy import digest
from .audit import ALL, extension
from .bound import least, missed
from .development import original, split
from .domain import cross, exclude, transfer
from .experiment import WAVES, clock, decode, export, score, test as assess, totals, train
from .native import ARMS, HERE, execute, fit
from .reference import check_training, event_receipt, infer, screen
from .run import load, sources

OUT = HERE/'results'


@lru_cache(None)
def evidence():
    with gzip.open(OUT/'witnesses.json.gz') as f:
        return json.load(f)


class Residual(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rec, cls.ns = train(3,'development')
        cls.model = cls.rec['fit']['model']
        cls.laws,cls.pool = transfer(OUT/'transfer.json',load(OUT/'test.json')['generator'])
        cls.held = {row(original()[0],(a,b)):m for a,b,m,_ in evidence()['held']}

    def test_seal(self):
        self.assertEqual(sources(),load(OUT/'lock.json'))

    def test_splits_and_history(self):
        dev,held = split(802)
        self.assertFalse(set(dev)&set(held))
        self.assertEqual((len(dev),len(held)),(10,15))
        self.assertEqual(self.rec['history'],67)
        self.assertLessEqual(len(self.rec['fit']['indices']),4)

    def test_weighted_fit(self):
        policy = check_training(self.rec,'development',self.held)
        self.assertEqual(len(policy),self.model[1])
        changed = deepcopy(self.rec)
        changed['fit']['model'][4] += 1
        changed['restored'] = digest(changed['fit'])
        with self.assertRaisesRegex(ValueError,'induction'):
            check_training(changed,'development',self.held)

    def test_no_derived_option_without_a_failure(self):
        hit = next(args for args,m in self.held.items() if not m)
        rec,ns = fit([hit],[0])
        self.assertEqual(rec['model'][1],0)
        self.assertEqual(infer([]),[0]*13)
        with self.assertRaises(ValueError):
            fit([hit],[-256])

    def test_novelty(self):
        old = exclude()
        cut = load(OUT/'transfer.json')['cut']
        self.assertEqual(self.pool,cross(self.laws,cut))
        for zs in self.pool.values():
            for a,b in zs:
                self.assertNotEqual(self.laws[a][1] in old,self.laws[b][1] in old)

    def test_full_transfer_census(self):
        # One task per join forces evaluation even after earlier successes.
        cases = [(row(self.laws,(a,b)),m) for a,b,m,_ in evidence()['transfer']]
        rows = array([x for x,m in cases])
        idx = np.arange(len(cases)+1,dtype=np.int32)
        for arm in ARMS:
            log,stats = execute(rows,idx,arm,self.model)
            for (args,defect),code in zip(cases,log,strict=True):
                self.assertEqual(not code,not defect)
                if 12000<=code<12010:
                    self.assertTrue(defect & (1<<(int(code)-12000)))
                if arm in ('compact','wide','removed'):
                    self.assertEqual(code,screen(args,defect,arm=='wide'))
                if arm in ('complete','bounded'):
                    self.assertLess(code,16384)

    def test_least_vector_on_development_catalogue(self):
        model = [0,3,0,2,1,1,2,1,2,3,1,0,0,0,0]
        rows = array(list(self.held))
        log,_ = execute(rows,np.arange(len(rows)+1,dtype=np.int32),'learned',model)
        self.assertFalse(np.any(log>=16384))
        self.assertEqual(int((log==0).sum()),sum(m==0 for m in self.held.values()))

    def test_unbounded_paths_use_exact_events(self):
        for args,mask in list(self.held.items())[:400]:
            if not mask or screen(args,mask)>=16384:
                proof,probes,charge,saved = extension(args,mask,ALL)
                self.assertEqual(bool(proof),bool(mask))
                self.assertGreater(probes,0)
                self.assertGreater(charge,0)
                if proof:
                    self.assertTrue(event_receipt(args,proof-12000)[-1])

    def test_empty_path_has_no_false_positive(self):
        args = next(x for x,m in self.held.items() if not m)
        for event in range(10):
            n,guard,charge,rejected = event_receipt(args,event)
            self.assertGreater(n,0)
            self.assertGreater(charge,guard)
            self.assertFalse(rejected)

    def test_guard_constraints(self):
        clauses = [(1,2,[(0,2,9)]),(1,3,[(2,3,5)]),(1,4,[(0,1,8),(2,4,5)])]
        v,proof = least(clauses)
        self.assertEqual(v,[2,0,3,0])
        self.assertEqual(missed(clauses,v),0)
        self.assertEqual(missed(clauses,[1,0,3,0]),1)
        with self.assertRaisesRegex(ValueError,'no least'):
            least(clauses[2:])

    def test_bad_native_inputs(self):
        rows = array(list(self.held)[:2])
        with self.assertRaises(ValueError):
            execute(rows,np.array([0,0,2],dtype=np.int32),'compact',self.model)
        with self.assertRaises(ValueError):
            execute(rows,np.array([0,2],dtype=np.int32),'learned',[0,1,8,1]+[0]*11)
        with self.assertRaises(ValueError):
            fit([row(self.laws,next(iter(self.pool.values()))[0])])

    def test_intervention_and_replay(self):
        record,_ = assess(export(self.rec),'trial')
        again,_ = assess(export(self.rec),'trial')
        self.assertEqual(record,again)
        arms = record['panels']['held']['arms']
        logs = decode(arms)
        self.assertTrue(np.array_equal(logs['removed'],logs['compact']))
        self.assertEqual(arms['removed']['work'],arms['compact']['work'])
        arms['removed']['log'] = '/////w=='
        with self.assertRaisesRegex(ValueError,'bad changes'):
            decode(arms)

    def test_clocks(self):
        values = np.array([0,3,3,50000000,50000001],dtype=np.uint64)
        self.assertTrue(np.array_equal(totals(clock(values)),values))
        with self.assertRaises(ValueError):
            clock(np.array([7,6],dtype=np.uint64))

    def test_charges_and_inclusive_cap(self):
        seq = np.arange(1,WAVES+1,dtype=np.uint64)
        record = dict(work=clock(seq*44000),counters=[[0]*4]*WAVES)
        result = score(np.ones(WAVES),1,record,clock(seq*14400),0,1,1)
        self.assertEqual(result['total_ns'],1+WAVES*14400)
        self.assertEqual(result['cold_ns'],14401)
        self.assertEqual(result['reuse_ns'],(WAVES-1)*14400)
        self.assertEqual(result['covered_work'],WAVES)
        self.assertEqual(result['covered_ns'],WAVES-1)

    def test_meter_identity_and_ceiling(self):
        bound = load(OUT/'bound.json')
        result = load(OUT/'summary.json')
        audit = load(OUT/'audit.json')
        for name in ('held','transfer'):
            z = result[name]
            c = audit['panels'][name]
            self.assertEqual(z['compact']['total_work']-z['learned']['total_work'],
                             c['learned_saved']-z['learned']['extension']-z['learned']['fit_work'])
            self.assertLessEqual(bound['work'][name]['minimum'],z['learned']['total_work'])
            self.assertEqual(c['complete_proofs'],c['residual'])
