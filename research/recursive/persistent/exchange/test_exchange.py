"""Adversarial certificate tests and checks outside the two native implementations."""
from copy import deepcopy
from itertools import product
from unittest import TestCase

from .audit import obstruction
from .domains import FIELD, GRAPH, draw, sample, table, validate
from .learn import FIXED, deploy, method, score
from .native import laboratory, vector
from .score import interval, summarize, verdict
from .study import OUT, design
from ..language.study import read
from ..library import digest


def brute(q):
    d = q['definition']
    def legal(row):
        for rule in d['laws']:
            u, v = row[rule[0]], row[rule[1]]
            if (u*v%7 == rule[2] if len(rule)==3 else u == v):
                return False
        return True
    return sum(map(legal, product(*q['hypotheses'])))


class Contract(TestCase):
    def test_frozen(self):
        self.assertEqual(design(), read(OUT/'lock.json'))

    def test_inverse_tables(self):
        for c in range(1,7):
            for x,y in product(range(1,7),repeat=2):
                self.assertEqual(bool(table(7,c)[x] & (1<<y)), x*y%7==c)

    def test_source_and_uniqueness(self):
        with self.assertRaises(ValueError):
            draw('x',FIELD,(6,800,20),True)
        used = set()
        sample('key',GRAPH,(6,500,0),2,used)
        with self.assertRaises(ValueError):
            sample('key',GRAPH,(6,500,0),2,used)

    def test_reject_invalid_law(self):
        q,_ = draw('x',FIELD,(5,1000,0))
        q['definition']['laws'][0][-1] = 0
        with self.assertRaises(ValueError):
            validate(q)

    def test_three_site_obstruction(self):
        q = dict(hypotheses=[[1],[1],[1]],definition=dict(
            domain=FIELD,alphabet=7,laws=[[1,0,1],[2,1,1],[2,0,2]]))
        self.assertEqual(obstruction(q)['values'],[1,1,1])
        q['definition']['laws'][2][2] = 1
        self.assertIsNone(obstruction(q))

    def test_no_code_or_method_edits(self):
        m = method(score((3,1)))
        m['body']['weights'][5] = -1
        with self.assertRaises(ValueError):
            deploy(m)
        for a in [[0]*20, [0]*20+[True], [0]*20+['x'], [10**9]*21]:
            with self.assertRaises(ValueError):
                vector(a)

    def test_reselect_strongest_in_every_resample(self):
        import numpy as np
        a = np.array([[1,9,3],[9,1,3]]*4)
        lo,hi = interval(a,'12')
        self.assertLess(lo,0)
        self.assertAlmostEqual(hi,0)

    def test_gate_is_conjunctive(self):
        groups = read(OUT/'assessment'/'summary.json')['groups']
        self.assertTrue(verdict(groups,'assessment')['passed'])
        for k, v in [('interval',[-.01,.2]),('room',0),('saving',0),('positive',0)]:
            copy = deepcopy(groups)
            copy[FIELD][2][k] = v
            self.assertFalse(verdict(copy,'assessment')['passed'])
        groups[GRAPH][1]['geometric'] = groups[GRAPH][0]['geometric']
        groups[GRAPH][1]['control'] = groups[GRAPH][0]['control']
        self.assertFalse(verdict(groups,'assessment')['passed'])


class Certificates(TestCase):
    @classmethod
    def setUpClass(cls):
        context = laboratory()
        cls.lab = context.__enter__()
        cls.addClassCleanup(context.__exit__,None,None,None)

    def setUp(self):
        self.lab.times = dict(split=0.,review=0.)

    def test_independent_exhaustion(self):
        used = set()
        qs = [r for domain in (GRAPH,FIELD)
              for r in sample('brute',domain,(6,400,500),16,used)]
        programs = dict(FIXED,learned=deploy(read(OUT/'training'/'method.json')))
        rows = self.lab.prove(qs,programs)
        for q,row in zip(qs,rows):
            self.assertEqual({a['count'] for a in row['claims'].values()},{brute(q['question'])})
        self.assertEqual(summarize(rows)['checked'],len(qs)*len(programs))

    def test_forced_contradiction(self):
        q = dict(hypotheses=[[0],[0,1],[1]],definition=dict(
            domain=GRAPH,alphabet=2,laws=[[1,0],[2,1]]))
        batch = [dict(question=q,id=digest(q),planted=False)]
        row = self.lab.prove(batch,dict(FIXED))[0]
        self.assertEqual(row['claims']['force'],dict(proof='.',cost=1,count=0))

    def test_corruption(self):
        q = dict(hypotheses=[[1,2],[1,2]],definition=dict(
            domain=FIELD,alphabet=7,laws=[[1,0,1]]))
        batch = [dict(question=q,id=digest(q),planted=False)]
        rows = self.lab.prove(batch,{'fixed':FIXED['force']})
        self.assertEqual(rows[0]['claims']['fixed'],dict(proof='.AB',cost=5,count=3))
        for field, value in [('proof','.'),('proof','.AA'),('proof','.ABX'),
                             ('proof','.C'),('proof','.AB\n5'),('cost',4),('count',4)]:
            corrupted = deepcopy(rows)
            corrupted[0]['claims']['fixed'][field] = value
            with self.assertRaises(ValueError):
                self.lab.verify(batch,corrupted,['fixed'])
        q['definition']['laws'][0][2] = 2
        with self.assertRaises(ValueError):
            self.lab.verify(batch,rows,['fixed'])
        # Even rebinding both question IDs must not rescue the wrong equation.
        batch[0]['id'] = rows[0]['id'] = digest(q)
        with self.assertRaises(ValueError):
            self.lab.verify(batch,rows,['fixed'])
