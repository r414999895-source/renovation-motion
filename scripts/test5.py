import unittest
from handoff5 import layout,us,clock

class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.data=dict(frames=303,fps=30,main=[dict(file='a',start=0,end=179),dict(file='b',start=179,end=303,zoom=[[0,100],[123,106]])],voice=[dict(file='v',start=0,end=303)])
    def test_duration(self):
        data=layout(self.data)
        self.assertEqual(sum(c['durationUs'] for c in data['main']),10100000)
        self.assertEqual(clock(179),'00:00:05,967')
    def test_last_frame(self):
        self.data['main'][1]['zoom'][-1][0]=124
        with self.assertRaises(ValueError):layout(self.data)
    def test_overlap(self):
        self.data['main'][1]['start']=178
        with self.assertRaises(ValueError):layout(self.data)
    def test_gap(self):
        self.data['main'][1]['start']=180
        with self.assertRaises(ValueError):layout(self.data)
    def test_voice(self):
        self.data['voice'][0]['end']=302
        with self.assertRaises(ValueError):layout(self.data)
    def test_caption(self):
        self.data['captions']=[dict(start=302,end=304,text='x')]
        with self.assertRaises(ValueError):layout(self.data)
    def test_duplicates(self):
        self.data['voice'][0]['file']='a'
        with self.assertRaises(ValueError):layout(self.data)
    def test_path(self):
        self.data['voice'][0]['file']='../x'
        with self.assertRaises(ValueError):layout(self.data)
