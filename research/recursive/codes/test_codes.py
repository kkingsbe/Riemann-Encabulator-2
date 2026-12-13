"""Falsification tests, independent verification and provenance for the study."""
import json
import unittest
from collections import Counter
from itertools import product
from random import Random
import sys
from pathlib import Path

import joint
import learn as L
from study import FINAL, read, summary, hashes
from truth import (HERE, RULES, TRIVIAL, REPS, FAMILIES, orbit, scan, valid, verify,
                   catalogue)

sys.path.insert(0,str(HERE.parent))
import panel
from problems import orbit as parent_orbit

ROOT=HERE/'results'


def replay_law(f, k, x):
    ring=x*(1+(k-1+len(x)-1)//len(x))
    return ''.join(str((f >> int(ring[i:i+k],2))&1) for i in range(len(x)))


def independent(k, f, r):
    # Use the upstream ring simulator on every local word, without any lookup
    # tables or packed updates from the native search. Return every compatible S.
    mapping={}
    for w in product('01', repeat=k+2):
        x=''.join(w)
        u=int(replay_law(f,k,x)[:3],2)
        v=int(replay_law(f,k,panel.update(r,x))[1])
        if mapping.setdefault(u,v)!=v:
            return []
    s=sum(bit<<a for a,bit in mapping.items())
    if len(mapping)!=8 or s in TRIVIAL or parent_orbit(s)==parent_orbit(r):
        return []
    return [(r,s)]


class Recodings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fit=json.loads(read(ROOT/'fit.json.gz'))
        cls.test=json.loads(read(ROOT/'holdout.json.gz'))

    def test_family_splits_and_chain(self):
        self.assertEqual(len(FAMILIES),83)
        self.assertEqual([parent_orbit(r) for r in range(256)],list(REPS))
        for run in self.fit['runs']:
            train,test=L.split(run['i'])
            self.assertEqual(list(train),run['train'])
            self.assertEqual(set(train)|set(test),set(RULES))
            self.assertFalse({REPS[r] for r in train}&{REPS[r] for r in test})
            self.assertEqual(run['histories']['recursive'][0],run['histories']['fixed'][0])
            for arm,steps in run['histories'].items():
                old=run['start']
                for step in steps:
                    for f,recipe,laws in step['found']:
                        if recipe[0]=='substitute':
                            _,a,b,j=recipe
                            self.assertIn(b,run['start'] if arm=='fixed' else old)
                            self.assertIn(a,old)
                            self.assertEqual(f,sum(((b >> ((z & ~(8>>j)) |
                                (((a>>z)&1)<<(3-j))))&1)<<z for z in range(16)))
                        elif recipe[0]=='flip':
                            self.assertEqual(f,recipe[1]^recipe[2])
                        for r,s in laws:
                            self.assertIn(r,train)
                            verify(4,f,r,s)
                    self.assertTrue(set(step['bank'])<=set(old)|{v[0] for v in step['found']})
                    old=step['bank']

    def test_catalogue(self):
        laws=list(catalogue())
        self.assertEqual(L.canonical(laws),L.canonical(self.fit['catalogue']))
        self.assertEqual(Counter(k for k,f,r,s in laws),{2:17,3:49,4:446})
        for k,f,r,s in laws:
            self.assertEqual(independent(k,f,r),[(r,s)])

    def test_scalar_and_native(self):
        rng=Random(102)
        for k in range(2,8):
            fs=[]
            while len(fs)<14:
                f=rng.getrandbits(1<<k)&~1
                if valid(k,f): fs.append(f)
            rules=rng.sample(RULES,15)
            expected=[sum((independent(k,f,r) for r in rules),[]) for f in fs]
            self.assertEqual(scan(k,fs,rules),expected)
        for bad in [0,True,3,65536,-2]:
            with self.assertRaises(ValueError):scan(4,[bad],[42])

    def test_joint(self):
        self.assertEqual(joint.check(),json.loads(read(ROOT/'joint.json')))
        for r,s in joint.PAIRS:
            self.assertEqual(independent(7,joint.FOUND,r),[(r,s)])
            with self.assertRaises(ValueError):verify(7,joint.FOUND,r,s^1)
            with self.assertRaises(ValueError):verify(7,joint.FOUND^2,r,s)
            for n in range(1,9):
                for bits in product('01',repeat=n):
                    word=''.join(bits)
                    self.assertEqual(replay_law(joint.FOUND,7,panel.update(r,word)),
                                panel.update(s,replay_law(joint.FOUND,7,word)))
        with self.assertRaises(ValueError):verify(2,8,42,34) # missing 101

    def test_heldout(self):
        self.assertEqual(self.fit['files'],hashes())
        self.assertEqual(self.test['fit'],L.digest(read(ROOT/'fit.json.gz')))
        self.assertEqual(self.test['seed'],(ROOT/'seed').read_text().strip())
        self.assertEqual(json.loads(L.canonical(summary(self.test['rows']))),json.loads(read(ROOT/'report.json')))
        for row in self.test['rows']:
            k=row['width']
            self.assertEqual(row['test'],list(L.split(row['i'])[1]))
            for name,out in row['out'].items():
                self.assertEqual(out['tried'],512)
                sources=set()
                for ix,f,pairs in out['winners']:
                    b=row['banks'][name][ix//32]
                    j,a=row['cards'][ix%32]
                    self.assertEqual(f,L.lift(b,j,a,k-3))
                    for r,s in pairs:
                        self.assertIn(r,row['test'])
                        sources.add(REPS[r])
                        verify(k,f,r,s)
                self.assertEqual(sorted(sources),out['sources'])

    def test_self_application(self):
        run=self.fit['runs'][3]
        self.assertNotIn(35976,run['start'])
        self.assertIn(35976,L.bank_at(run,'recursive',5))
        self.assertIn(51336,L.bank_at(run,'recursive',6))
        self.assertEqual(51336,L.compose4(35976,[L.RAW[0],35976,*L.RAW[2:]]))
        self.assertEqual(L.lift(51336,0,546,4),joint.FOUND)
        row=self.test['rows'][7]
        self.assertIn([30,joint.FOUND,[list(p) for p in joint.PAIRS]],row['out'][FINAL]['winners'])
        tx=json.loads(read(ROOT/'intervention.json.gz'))['interventions'][3]
        self.assertEqual(tx['intact'],tx['restored'])
        self.assertEqual([len(t) for t in tx['one']['sources']],[5,8])
        self.assertEqual([len(t) for t in tx['intact']['sources']],[7,10])

    def test_repeat(self):
        import confirm
        rep=json.loads(read(ROOT/'confirmation.json.gz'))
        self.assertEqual(rep['seed'],(ROOT/'confirmation.seed').read_text().strip())
        self.assertEqual(len(rep['rows']),256)
        self.assertEqual(rep['summary'],confirm.summarize(rep['rows']))
        for row in rep['rows']:
            self.assertEqual(len(row['test']),41)
            for arm,bank in row['banks'].items():
                self.assertEqual(len(set(bank)),16)
                self.assertTrue(all(L.full(f) for f in bank))


if __name__=='__main__':
    unittest.main()
