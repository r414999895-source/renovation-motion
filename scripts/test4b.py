import unittest
from guard4 import audit
from relink4 import score,locate,np
class Fourth(unittest.TestCase):
    def setUp(self):
        self.t=dict(frames=2,handsEnabled=True,rows=[dict(frame=f,hands=[dict(box=[10,500,100,600])],count=1,eyes=[540,680],box=[400,580,600,850]) for f in [0,1]])
        self.j=dict(moves=[[0,2,100,110]])
    def test_gap(self):
        self.t['rows'].pop()
        with self.assertRaises(ValueError):audit(self.t,self.j)
    def test_missing_hand(self):
        self.assertIn([0,'手部待确认'],audit(self.t,self.j)['events'])
    def test_edge(self):
        self.assertIn([1,'手越界'],audit(self.t,self.j)['events'])
    def test_overlay(self):
        self.j['overlays']=[dict(start=0,end=1,box=[20,500,80,600])]
        self.assertIn([0,'手与图文框相交'],audit(self.t,self.j)['events'])
    def test_short(self):
        self.assertIsNone(locate([1],[.5],1,31))
    def test_end(self):
        self.assertEqual(locate([0,1],[.5,1.5],2,60)[0],0)
    def test_recover(self):
        x=np.random.default_rng(33).integers(0,255,(100,64,36),dtype=np.uint8)
        self.assertEqual(score(x,x[34:60])[1],34)
    def test_no_window(self):
        self.assertIsNone(score(np.zeros((1,)),np.zeros((25,))))
