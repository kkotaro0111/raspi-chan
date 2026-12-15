import unittest
from unittest.mock import patch
from raspi_chan import web_search as web


class SearchTests(unittest.TestCase):
    def test_html(self):
        parser = web.Results()
        parser.feed('<div id="web"><ol><li><a href="https://example.org/">山<b>頂</b></a>'
                    '<div>高さ &amp; 標高</div></li><li><a href="file:///x">X</a>'
                    '<div>Y</div></li></ol></div>')
        self.assertEqual(parser.items, [('山頂', '高さ & 標高', 'https://example.org/')])

    def test_empty(self):
        with patch.object(web, 'search', return_value=[]), patch.object(web, 'answer') as answer:
            with self.assertRaises(SystemExit):
                web.main('テスト')
            answer.assert_not_called()

    def test_answer(self):
        with patch.object(web, 'run_prompt') as run:
            run.return_value.stdout = 'CLI\n> 短縮された質問…\n回答です。\n[ Prompt: 10 ]'
            self.assertEqual(web.answer('質問', [('題', '抜粋', 'https://example.org')]), '回答です。')
            self.assertIn('抜粋', run.call_args.args[1])
