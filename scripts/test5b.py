import unittest,tempfile
from delivery5 import schema,intervals,local,Path

class Delivery(unittest.TestCase):
    def setUp(self):
        s=dict(id='x',inUs=0,outUs=1000000)
        self.data=dict(fps=30,frames=90,insert=[dict(file='i.mp4',start=30,end=60)],subs=[[0,30,'甲'],[30,60,'乙']],
             cuts=[dict(start=i*30,end=(i+1)*30,frames=30,source=dict(s),group='a') for i in range(3)])
        self.data['cuts'][1]['insert']=dict(s)
    def test_full(self):
        self.assertEqual(schema(self.data),[[0,90,100,100]])
        self.assertEqual(intervals(self.data),[(0,30,None),(30,60,'i.mp4'),(60,90,None)])
    def test_overlap(self):
        self.data['insert'].append(dict(start=50,end=80,file='z.mp4'))
        with self.assertRaises(ValueError):schema(self.data)
    def test_drift(self):
        self.data['insert'][0]['end']=61
        with self.assertRaises(ValueError):schema(self.data)
    def test_source(self):
        self.data['cuts'][1]['insert']['outUs']=2000000
        with self.assertRaises(ValueError):schema(self.data)
    def test_caption(self):
        self.data['subs'][1][0]=20
        with self.assertRaises(ValueError):schema(self.data)
    def test_move(self):
        self.data['moves']=[[0,30,100,100],[30,90,108,115]]
        with self.assertRaises(ValueError):schema(self.data)
    def test_limit(self):
        self.data['moves']=[[0,90,100,125]]
        with self.assertRaises(ValueError):schema(self.data)
    def test_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/'project').mkdir()
            (p/'x').touch()
            with self.assertRaises(ValueError):local(p/'project','../x')
