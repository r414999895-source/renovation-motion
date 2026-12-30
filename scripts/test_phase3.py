import unittest,tempfile
from pathlib import Path
from render_cache import cached,key_for,preview_cmd,digest
try:
    from jumps import assess,cv2,np
except ModuleNotFoundError as exc:
    if exc.name not in ('cv2','numpy'):raise
    cv2=None

class CacheTests(unittest.TestCase):
    def test_key(self):
        old=preview_cmd('ff','a',1,30,'cpu','b')
        for t,n,mode in [(2,30,'cpu'),(1,31,'cpu'),(1,30,'gpu')]:
            self.assertNotEqual(key_for(old),key_for(preview_cmd('ff','a',t,n,mode,'b')))
        self.assertEqual(key_for(dict(a=1,b=2)),key_for(dict(b=2,a=1)))

    def test_corruption_and_source(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            src=root/'in'
            src.write_bytes(b'abc')
            def run(n):
                return cached({'src':digest(src)},root/'cache',root/n,
                    lambda p:p.write_bytes(src.read_bytes()),lambda p:self.assertEqual(digest(p),digest(src)))
            self.assertEqual(run('a.mov'),'miss')
            self.assertEqual(run('b.mov'),'hit')
            next((root/'cache').glob('*.mov')).write_bytes(b'bad')
            self.assertEqual(run('c.mov'),'miss')
            src.write_bytes(b'xyz')
            self.assertEqual(run('d.mov'),'miss')
            with self.assertRaises(FileExistsError):run('a.mov')
            self.assertEqual((root/'a.mov').read_bytes(),b'abc')

    def test_reject_partial(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def reject(p):raise ValueError
            with self.assertRaises(ValueError):
                cached({},root,root/'out.mp4',lambda p:p.write_bytes(b'x'),reject)
            self.assertFalse(list(root.iterdir()))

@unittest.skipIf(cv2 is None,'OpenCV optional')
class FlowTests(unittest.TestCase):
    def setUp(self):
        self.x=cv2.GaussianBlur(np.random.default_rng(77).integers(0,255,(640,360),dtype=np.uint8),(5,5),0)
    def test_no_texture(self):
        self.assertEqual(assess(*[np.zeros_like(self.x)]*4)['state'],'review')
    def test_fixed(self):
        self.assertEqual(assess(*[self.x]*4)['state'],'stable')
    def test_translation(self):
        y=np.roll(self.x,5,axis=1)
        self.assertEqual(assess(self.x,self.x,y,y)['state'],'jump')
    def test_scale(self):
        y=cv2.warpAffine(self.x,cv2.getRotationMatrix2D((180,320),0,1.06),(360,640))
        self.assertEqual(assess(self.x,self.x,y,y)['state'],'jump')
    def test_pan(self):
        self.assertEqual(assess(*(np.roll(self.x,i*4,axis=1) for i in range(4)))['state'],'stable')
