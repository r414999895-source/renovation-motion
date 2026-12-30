"""Run offline with Python 3.9+ and Node. No media codecs or project files required."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
from camera import affine, sample_plan, zoom_track
from test_review import ReviewTests
from test_phase3 import CacheTests, FlowTests

HERE = Path(__file__).resolve().parent
CUTS = [782,1897,1960,2293,2532,2618,2877,2934,2966,3047,3099,3185,3242,3356]
MOVES = [
    (0,41,103,107),(125,206,111,104),(279,320,110,110),(581,635,102,102),
    (741,847,102,114),(1041,1096,108,103),(1233,1276,109,109),(1358,1407,106,111),
    (1484,1538,101,101),(1642,1719,104,113),(1863,1972,104,116),(1972,1983,116,116),
    (1983,2025,116,112),(2090,2146,103,103),(2232,2336,101,112),(2459,2514,116,116),
    (2514,2674,116,101),(2841,3029,100,118),(3029,3038,118,118),(3038,3197,118,104),
    (3197,3205,104,104),(3205,3394,104,120),(3394,3404,120,120)
]

class CameraTests(unittest.TestCase):
    def test_v4_parameters(self):
        z, flags = zoom_track(3404, MOVES, CUTS, limit=.15)
        self.assertFalse(flags)
        self.assertLessEqual(max(abs(z[i]-z[i-1]) for i in CUTS), .15)
        quantized = str([round(x*1000000) for x in z]).encode()
        self.assertEqual(hashlib.sha256(quantized).hexdigest(),
                         '0396bd8db5accf492ee09020de86eb2358ee243d700374d57ac25716c2cda8ce')

    def test_anchor(self):
        for z in (100,115,120):
            for (a,b,c), expected in zip(affine(z,(492,671)),(492,671)):
                self.assertAlmostEqual(a*492+b*671+c,expected)

    def test_cut_and_hold(self):
        self.assertEqual(zoom_track(10,[(0,5,100,100),(5,10,106,106)],[5])[1],{5:6})
        self.assertEqual(zoom_track(4,[(0,2,110,110)])[0],[110,110,100,100])
        with self.assertRaises(ValueError):
            zoom_track(5,[(0,1,100,105)])

    def test_project_camera(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)/'v01'
            subprocess.run(['node',HERE/'motion.cjs','build',HERE.parent/'assets/project.json',target],check=True)
            plan = json.loads((target/'plan.json').read_text('utf8'))
            z, flags = sample_plan(plan)
            self.assertFalse(flags)
            self.assertEqual((len(z),z[0],z[119],z[120]),(180,100,112,100))
            plan['camera']['moves'][0][1] -= 1
            with self.assertRaises(ValueError):
                sample_plan(plan)

if __name__ == '__main__':
    subprocess.run(['node','--test','--test-reporter=spec',HERE/'regression.cjs'],check=True)
    unittest.main(verbosity=2)
