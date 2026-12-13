import unittest
import information as I
import numpy as np

class TestDesign(unittest.TestCase):
    def test_uncertainty_updates(self):
        for i in range(4):
            m = I.E.Memory()
            for n in range(3):
                x = I.E.features(I.E.EXPERT,(23,132),32,I.E.slate(I.E.EXPERT,n+100*i))
                m.add(x[:8],[(j,j*j) for j in range(8)])
            order = I.design(x,I.precision_inverse(m))
            prefix = [0,1]
            for j in order[2:]:
                z = x[prefix]-x[prefix].mean(0)
                k = m.gram/8+I.E.PENALTY*np.eye(I.E.DIM)+z.T@z
                y = x-x[prefix].mean(0)
                scores = np.diag(y@np.linalg.solve(k,y.T)).copy()
                scores[prefix] = -1
                self.assertEqual(np.argmax(np.rint(scores*1e10)),j)
                prefix.append(j)

    def test_focused(self):
        x = I.E.features(I.E.EXPERT,(23,132),32,I.E.slate(I.E.EXPERT,100))
        w = np.arange(I.E.DIM)
        picks = I.design(x,I.precision_inverse(I.E.Memory()),w)
        eligible = set(np.argsort(-(x[2:]@w),kind='stable')[:31]+2)
        self.assertEqual(len(set(picks)),8)
        self.assertEqual(picks[:2],[0,1])
        self.assertTrue(set(picks[2:])<=eligible)
