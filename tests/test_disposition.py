import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from raspi_chan.disposition import Disposition, HALF_LIFE, MOOD_SECONDS, motion
from raspi_chan.curiosity import choose, INTERESTS
from raspi_chan.mind import prompt_for
from screen import indicator


class DispositionTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'traits.json'
        self.d = Disposition(INTERESTS,self.path)

    def test_decay_across_restart(self):
        self.d.observe('花びらが舞う。',100)
        score = self.d.plan(100)['scores']['花びら']
        self.assertGreater(score,0)
        other = Disposition(INTERESTS,self.path)
        self.assertAlmostEqual(other.plan(100+HALF_LIFE)['scores']['花びら'],score/2)

    def test_hold_then_calm(self):
        self.d.observe('風が心地よい。',100)
        self.d.observe('水が流れる。',160)
        self.assertEqual(self.d.plan(160)['mood'],'ごきげん')
        self.assertEqual(Disposition(INTERESTS,self.path).plan(100+MOOD_SECONDS)['mood'],'穏やか')
        self.d.observe('新しい発見だ。',400)
        self.assertEqual(self.d.plan(400)['mood'],'好奇心')

    def test_rotation(self):
        topics = []
        for i in range(40):
            plan = self.d.plan(100+i)
            self.assertNotIn(plan['focus'],topics[-4:])
            self.assertIn(plan['focus'],prompt_for([],False,plan))
            topics.append(plan['focus'])

    def test_web_interest(self):
        self.assertEqual(choose([],[],{'星':5}),'星')
        self.assertNotEqual(choose([],['星'],{'星':5}),'星')

    def test_motion_and_busy(self):
        for mood in range(3):
            poses = [motion(t/10,mood) for t in range(240)]
            self.assertGreater(len(set(poses)),12)
            self.assertGreater(max(x for x,_,_ in poses),0)
            self.assertLess(min(x for x,_,_ in poses),0)
        self.assertNotEqual(indicator(0).tobytes(),indicator(6).tobytes())

    def test_bad_file(self):
        self.path.write_text('invalid')
        self.assertEqual(Disposition(INTERESTS,self.path).plan(400)['mood'],'穏やか')
