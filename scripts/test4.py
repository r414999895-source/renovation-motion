import unittest
from keyframes4 import recommend,cap_for
from broll4 import lexical,rank
from plan4 import groups
import numpy as np
class VisionTests(unittest.TestCase):
    def setUp(self):
        self.t=dict(frames=180,handsEnabled=True,rows=[dict(count=1,eyes=[540,680],box=[420,580,650,850],hands=[dict(box=[380,900,600,1300])],frame=0)])
    def test_group(self):
        x=recommend(self.t,dict(cuts=[70],cues=[dict(frame=143,text='千万别')]))
        self.assertLess(x['cutDelta']['70'],.3)
        self.assertEqual(x['moves'][0][1],144)
    def test_locked(self):
        self.assertIsNone(recommend(self.t,dict(locked=True))['moves'])
    def test_multi(self):
        self.t['rows'][0]['count']=2
        self.assertIsNone(recommend(self.t,{})['moves'])
    def test_tool(self):
        self.assertIsNone(recommend(self.t,dict(protect=[[0,200,80,800]]))['moves'])
    def test_prior(self):
        self.assertEqual(recommend(self.t,dict(prior=[[0,180,113,101]]))['status'],'retain-curve')
    def test_rank(self):
        items=[dict(name=str(i),features=[x],duration=1,seconds=[.4],sha=str(i)) for i,x in enumerate([[1,0],[0,1]])]
        self.assertEqual(rank('a',np.array([0,1]),items,2,'visual')[0]['file'],'1')
        self.assertTrue(rank('a',np.array([0,1]),items,2)[0]['short'])
    def test_groups(self):
        self.assertEqual(len(groups(dict(edit=dict(rate=dict(num=30,den=1),segments=[dict(group='m',start=0,end=30),dict(group='m',start=31,end=50)])))),2)
    def test_lex(self):
        self.assertGreater(lexical('地漏芯','加长地漏芯'),lexical('地漏芯','家具进场'))
