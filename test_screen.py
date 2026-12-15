import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from screen import lines, render, rgb565, Image
from mind import create, recall, remember, valid, prompt_for
from personality import expression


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

    @patch('mind.infer',side_effect=['どうするか。','虹の色がきれいだな。'])
    def test_retry(self, infer):
        self.assertEqual(create([]),'虹の色がきれいだな。')
        self.assertEqual(infer.call_count,2)

    @patch('mind.infer',return_value='質問です。')
    def test_no_fallback(self, infer):
        self.assertEqual(create([]),'')
        self.assertEqual(infer.call_count,2)

    @patch('mind.infer',side_effect=TimeoutError)
    def test_timeout(self, infer):
        self.assertEqual(create([]),'')

    @patch('mind.random.random',return_value=0)
    def test_memory(self, _):
        with TemporaryDirectory() as d, patch('mind.MEMORY',Path(d)/'history.json'):
            history = recall()
            for n in range(26):
                remember(history,'光と音の記憶だ。')
            self.assertEqual(len(recall()),24)
            self.assertIn('光と音の記憶だ。',prompt_for(recall(),False))
