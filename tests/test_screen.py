import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from screen import lines, render, rgb565, Image
from raspi_chan.mind import create, recall, remember, valid, prompt_for
from raspi_chan.personality import expression


class DisplayTests(unittest.TestCase):
    def test_wrap(self):
        for n in range(1,29):
            text = 'あ'*n
            rows = lines(text)
            self.assertEqual(''.join(rows),text)
            self.assertLessEqual(len(rows),3)
            self.assertTrue(all(len(row)<=10 for row in rows))

    def test_color(self):
        img = Image.new('RGB',(3,1))
        img.putdata([(255,0,0),(0,255,0),(0,0,255)])
        self.assertEqual(rgb565(img),bytes.fromhex('00f8 e007 1f00'))

    def test_silent(self):
        self.assertNotEqual(rgb565(render('')),rgb565(render('',True)))
        self.assertEqual(len(render('').crop((850,0,1280,720)).getcolors()),1)

    def test_expressions(self):
        self.assertEqual(expression('不思議だ。'),2)
        self.assertEqual(expression('いいなあ。'),1)
        self.assertEqual(expression(''),0)


class GenerationTests(unittest.TestCase):
    def test_wrong_time_truncation_and_similar(self):
        self.assertTrue(valid("おなかがぽかぽかだ。",[],16))
        self.assertFalse(valid('朝の光が好きだ。',[],16))
        self.assertFalse(valid('この状況では、音や光は私自身の頭部とその温度を表。',[],16))
        self.assertFalse(valid('雲のかけらを拾ったよ。',['雲のかけらを拾った。'],16))
        self.assertTrue(valid('雲のかけらを拾った。',[],16))

    @patch('raspi_chan.mind.infer',side_effect=['どうするか。','虹の色がきれいだな。'])
    def test_retry(self, infer):
        self.assertEqual(create([]),'虹の色がきれいだな。')
        self.assertEqual(infer.call_count,2)

    @patch('raspi_chan.mind.infer',return_value='質問です。')
    def test_no_fallback(self, infer):
        self.assertEqual(create([]),'')
        self.assertEqual(infer.call_count,2)

    @patch('raspi_chan.mind.infer',side_effect=TimeoutError)
    def test_timeout(self, infer):
        self.assertEqual(create([]),'')

    @patch('raspi_chan.mind.random.random',return_value=0)
    def test_memory(self, _):
        with TemporaryDirectory() as d, patch('raspi_chan.mind.MEMORY',Path(d)/'history.json'):
            history = recall()
            for n in range(26):
                remember(history,'光と音の記憶だ。')
            self.assertEqual(len(recall()),24)
            self.assertIn('光と音の記憶だ。',prompt_for(recall(),False))


class HoldTests(unittest.TestCase):
    def test_corner_only(self):
        from screen import DOT_POS
        from PIL import ImageChops
        old = render('テストの一言。')
        new = render('テストの一言。',phase=0)
        x,y = DOT_POS
        self.assertEqual(ImageChops.difference(old,new).getbbox(),(x+5,y+3,x+56,y+14))
        self.assertGreater(y,600)

    def test_hold_retry_replace_sleep(self):
        from concurrent.futures import Future
        import screen
        frames = []
        old, new = '風が吹いている。','星がきれいだな。'
        first, second, pending = Future(),Future(),Future()
        second.set_result(new)
        def present(data):
            frames.append(data)
            if len(frames)==1:
                first.set_result('')
        with patch.object(screen,'STOP') as stop, patch.object(screen,'active',side_effect=[True,True,True,False]), \
             patch.object(screen,'recall',return_value=[old]), patch.object(screen,'remember') as remember, \
             patch.object(screen,'Disposition') as traits, patch.object(screen,'ThreadPoolExecutor') as pool, \
             patch.object(screen,'motion',return_value=(0,0,0)), patch.object(screen.time,'monotonic',side_effect=[0,0,0,1,1,62,62,63,63]):
            stop.is_set.side_effect=[False]*4+[True]
            traits.return_value.until=0
            pool.return_value.submit.side_effect=[first,second,pending]
            screen.show(present,60,'1.5',False)
            remember.assert_called_once_with([old],new)
            self.assertEqual(frames[0],rgb565(render(old,phase=0)))
            self.assertEqual(frames[1],rgb565(render(old)))
            self.assertEqual(frames[2],rgb565(render(new,True,phase=620%18)))
            self.assertEqual(frames[3],rgb565(render('',True)))
