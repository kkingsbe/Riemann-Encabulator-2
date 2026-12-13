"""Correctness, falsification, budget and isolation tests for the three studies."""
from fractions import Fraction
from pathlib import Path
from random import Random
import json
import unittest

from engine import INITIAL, Solver, edit, random_program
from formula import AlgebraSolver, SWEEP, apply as multiply
from panel import HERE, all_rings, certify, difference, imported, rank
from portfolio import apply
from problems import ca_ranks, check, generate, orbit


class MathematicalTests(unittest.TestCase):
    def test_universal(self):
        panel=json.loads((HERE/'panel.json').read_text())
        result=certify(panel)
        self.assertEqual(result['lower_bound'],8)
        self.assertEqual(result['sites'],128)
        self.assertEqual(result['rank_histogram'],{0:3,4:3,5:6,6:22,7:54,8:168})
        for bad in [panel[1:], ['0'*16]+panel[1:], [panel[1]]+panel[1:]]:
            with self.assertRaises(ValueError):
                certify(bad)

    def test_rotation_and_small_words(self):
        for w in ['1','01','0001','010101101100','001011']:
            self.assertEqual(difference(14,w),difference(14,w[1:]+w[:1]))
        known=['0001','0111','00000101','00001001','00001011','00001101','00101111']
        self.assertEqual(rank(difference(14,s) for s in known),7)
        self.assertEqual(all_rings(14),7)
        self.assertEqual(all_rings(204),0)
        self.assertEqual({k:all_rings(k) for k in range(256)},ca_ranks())

    def test_checker_agreement(self):
        upstream=imported(Path('../accumulation/bridge/check.py'))
        words=json.loads((HERE/'panel.json').read_text())
        rng=Random(1001)
        for rule in range(256):
            f=[rng.randrange(-3,4) for _ in range(16)]
            potential=[rng.randrange(-7,8) for _ in range(8)]
            boundary=[potential[i//2]-potential[i%8] for i in range(16)]
            for v in [f,boundary,[int(i>>2==2) for i in range(16)]]:
                expected=upstream.check(rule,4,v)
                self.assertEqual(expected,all(
                    sum(a*b for a,b in zip(difference(rule,w),v))==0 for w in words))

    def test_unseen_symmetries(self):
        for k in range(256):
            reverse=sum(((k>>int(f'{i:03b}'[::-1],2))&1)<<i for i in range(8))
            self.assertEqual(orbit(k),orbit(reverse))
            self.assertEqual(orbit(k),orbit(255-int(f'{k:08b}'[::-1],2)))

    def test_verified_tasks(self):
        rng=Random(31)
        for domain in ['ca','ode','graph']:
            for j in range(5):
                task=generate(domain,j)
                s=Solver(task)
                programs=[random_program(rng) for _ in range(12)]
                answers=[s.run(p) for p in programs]
                reverse=Solver(task)
                self.assertEqual(answers,[reverse.run(p) for p in programs[::-1]][::-1])
                for cost,panel in answers:
                    self.assertEqual(check(task,panel),cost)
                for bad in [(),(0,0),(len(task.cost),),(-1,), (True,)]:
                    with self.assertRaises(ValueError):
                        check(task,bad)
                with self.assertRaises(ValueError):
                    s.run((999,)*8)

    def test_rational_comparisons(self):
        for domain in ['ca','ode','graph']:
            s=AlgebraSolver(generate(domain,77))
            for f in SWEEP+((3,-8,1,-5),(-8,4,-2,-3)):
                def score(row):
                    i,g,c,r,h=row
                    value=Fraction(1)
                    for val,power in zip((g,c,r,h),f):
                        value*=Fraction(val)**power
                    return value,g,-c,-i
                self.assertEqual(s.select(0,f),max(s.features(0),key=score)[0])
                cost,p=s.run(f)
                self.assertEqual(check(s.task,p),cost)

    def test_self_application(self):
        calls=[]
        def objective(candidate):
            calls.append(candidate)
            return sum(candidate)
        self.assertLessEqual(sum(edit(INITIAL,INITIAL,objective,range(8))),sum(INITIAL))
        self.assertEqual(len(calls),9)
        self.assertEqual(apply([1]+[-1]*7,[3,2]+[0]*6),(1,2)+(0,)*6)
        self.assertEqual(multiply((1,-1,0,1),(0,1,2,0)),(1,0,2,1))
        with self.assertRaises(ValueError):
            AlgebraSolver(generate('ca',12)).run((9999,0,0,0))


if __name__=='__main__':
    unittest.main()
