import unittest
from random import Random
import independent as I
from study import C, STATIC, fresh, classroom
import core as M


class TestMachine(unittest.TestCase):
    def test_complete_instruction_set(self):
        # Exercise every guard, operation, source and byte position.
        r=Random(892)
        for code in range(256):
            for slot in range(8):
                p=M.assemble(*([224]*slot+[code]))
                pop=[r.getrandbits(64) for _ in range(4)]
                seed=r.getrandbits(64)
                self.assertEqual(M.generate(p,pop,seed,16,0),I.edits(p,pop,seed,16))
        with self.assertRaises(ValueError):
            M.generate(-1,[0]*4,0,12,4)

    def test_losses(self):
        r=Random(38)
        for k in (4,5):
            for _ in range(800):
                a,b=r.randrange(256),r.randrange(256)
                w=r.getrandbits((1<<k)-1)
                self.assertEqual(I.loss(k,a,b,w),M.native().defect(k,a,b,w))
        for width,f,a,b in M.catalogue():
            if width==4:
                self.assertEqual(M.native().defect(width,a,b,f>>1),0)
                self.assertEqual(I.loss(width,a,b,f>>1),0)

    def test_full_search(self):
        graph,oracle,edges=M.graph_suite(334,4,100)
        rows=[(4,42,34,1,96),(4,14,184,3,96),(5,247,209,6,256),(5,42,34,789,256)]+graph
        r=Random(77)
        policies=list(STATIC.values())+[r.getrandbits(64) for _ in range(12)]
        blocks=M.evaluate(policies,rows,oracle)
        for program,block in zip(policies,blocks,strict=True):
            for row,obs in zip(rows,block,strict=True):
                self.assertEqual(obs.tolist(),I.solve(program,row,edges))
        self.assertEqual(M.evaluate(policies[::-1],rows,oracle).tolist(),blocks[::-1].tolist())

    def test_no_history(self):
        rows=M.episodes(4,[42,76],4,80,123)
        p=[M.BASE,M.LOCAL,M.BASE]
        trial=M.evaluate(p,rows)
        self.assertEqual(trial[0].tolist(),trial[2].tolist())
        self.assertEqual(trial[:,::-1].tolist(),M.evaluate(p,rows[::-1]).tolist())
        for bad in [[(4,0,0,0,2)],[(6,3,2,0,128)],[(0,0,0,0,80)]]:
            with self.assertRaises(ValueError): M.evaluate(p,bad)

    def test_roles(self):
        for i in range(40):
            d=M.partition(i)
            left=set(d['train'])|set(d['adapt'])
            self.assertEqual(len(left),24)
            self.assertFalse(left.intersection(d['held']+d['held5']))
        p=list(STATIC.values())
        selected,log=classroom(p,d['adapt'],17,1)
        self.assertEqual(set(log['pool']),set(fresh(M.key(17,'pupils'))))
        for i,a in enumerate(p):
            self.assertEqual(log['children'][i],I.edits(a,log['pool'],M.key(17,'edit'),C['edits']))
            self.assertIn(selected[i],[log['pool'][0]]+log['children'][i])


if __name__=='__main__':
    unittest.main()
