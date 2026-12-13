import unittest
from random import Random
import numpy as np
import editor as E
from independent import solve

class TestMemory(unittest.TestCase):
    def test_slates(self):
        for parent in (0,2**64-1,E.EXPERT):
            deck = E.slate(parent,91)
            variants = [E.change(parent,*pair) for pair in deck]
            self.assertEqual(len(set(variants)),64)
            for v in variants:
                self.assertEqual(sum(b!=0 for b in (v^parent).to_bytes(8,'little')),1)

    def test_matched_start_and_exploration(self):
        x = E.features(E.EXPERT,(20,132),32,E.slate(E.EXPERT,19))
        blank = E.Memory().weights()
        self.assertEqual(E.choose(x,blank),list(range(8)))
        self.assertEqual(E.choose(x,blank,True),list(range(8)))
        picks = E.choose(x,list(range(E.DIM)),True)
        self.assertEqual(picks[:2],[0,1])
        self.assertEqual(len(set(picks)),8)

    def test_centering_and_batch_fit(self):
        memory = E.Memory()
        shifted = E.Memory()
        blocks = []
        rewards = []
        for i in range(8):
            rng = Random(i)
            x = E.features(E.EXPERT,(25,165),32,E.slate(E.EXPERT,i))[:8]
            outcomes = [(rng.randrange(32),rng.randrange(100)) for _ in range(8)]
            memory.add(x,outcomes)
            shifted.add(x,[(m+1,r+20) for m,r in outcomes])
            blocks.append(x-x.mean(axis=0))
            y = np.array([-64*m-r for m,r in outcomes])
            rewards.extend(y-y.mean())
        z = np.vstack(blocks)
        direct = np.linalg.solve(z.T@z+E.PENALTY*np.eye(E.DIM),z.T@rewards)
        self.assertEqual(memory.weights(),np.rint(direct*1e6).astype(int).tolist())
        self.assertEqual(shifted.weights(),memory.weights())
        self.assertFalse(any(memory.weights(False)[E.CODE_DIM:]))

    def test_selection(self):
        p = E.EXPERT
        deck = E.slate(p,123)
        costs = {j:(2,20) for j in range(8)}
        self.assertEqual(E.best(p,(2,20),deck,list(costs),costs),p)
        costs[5] = (1,100)
        self.assertEqual(E.best(p,(2,20),deck,list(costs),costs),E.change(p,*deck[5]))

    def test_disjoint(self):
        for seed in range(10):
            s = E.partition(seed)
            self.assertFalse(set(s['train']) & set(s['adapt']))
            self.assertFalse(set(s['train']+s['adapt']) & set(s['held']+s['held5']))

    def test_state_is_frozen(self):
        s = E.partition(15)
        weights = {'random':[0]*E.DIM, 'trial':list(range(E.DIM))}
        before = E.canonical(weights)
        a = E.deploy(weights,s['adapt'],22)
        self.assertEqual(before,E.canonical(weights))
        self.assertEqual(E.deploy(weights,s['adapt'],22),a)
        self.assertEqual(a['picks']['random'], list(range(8)))

    def test_interpreter(self):
        s = E.partition(31)
        for k,tag in [(4,'held'),(5,'held5')]:
            rows = E.episodes(k,s[tag][:2],1,E.WIDTH_BUDGET[k],9876)
            pupils = E.fresh(12)
            self.assertEqual(E.evaluate(pupils,rows).tolist(),
                             [[solve(p,row) for row in rows] for p in pupils])

if __name__=='__main__':
    unittest.main()
