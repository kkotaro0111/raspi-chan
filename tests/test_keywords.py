import tempfile
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import patch

from raspi_chan import keyword_search as k
from raspi_chan import curiosity
from raspi_chan.mind import valid

ROWS = [('東京スカイツリー', '世界一の高さ634mの秘密。', 'https://example.org/')]


class KeywordTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        config = patch.multiple(k,FILE=root/'keywords.txt',STATE=root/'state.json')
        config.start()
        self.addCleanup(config.stop)
        k.FILE.write_text('# 無効\n@percent=100\n東京スカイツリー 高さ\n')

    @patch('raspi_chan.keyword_search.search',return_value=ROWS)
    def test_search(self,search):
        src=k.discover()
        self.assertTrue(k.grounded('東京スカイツリーの高さは634m。',src))
        self.assertFalse(k.grounded('東京スカイツリーは635m。',src))
        self.assertFalse(k.grounded('東京スカイツリーは世界一の高さ634mの建物です。',src))
        self.assertFalse(k.grounded('高さは634m。',src))
        self.assertIsNone(k.discover())
        search.assert_called_once_with('東京スカイツリー 高さ')
        self.assertEqual(k.STATE.stat().st_mode & 0o777,0o600)

    @patch('raspi_chan.keyword_search.search',return_value=ROWS)
    def test_online(self,search):
        with patch('raspi_chan.mind.infer',return_value='東京スカイツリーの高さは634m。'):
            result=curiosity.next_thought(['秘密'], '1.5',55,Event(),True)
        self.assertIsInstance(result,k.KeywordText)
        self.assertTrue(valid(result,[],19,True))
        self.assertEqual(k.load()[-1]['candidate'],result)

    @patch('raspi_chan.keyword_search.search')
    def test_skip(self,search):
        with patch('raspi_chan.mind.create',return_value=''):
            curiosity.next_thought([], '1.5',55,Event(),False)
        for line in ['# 風鈴','@percent=0\n雨','@minutes=0\n雨','https://example.org','a@example.org']:
            k.FILE.write_text(line)
            self.assertIsNone(k.discover())
        search.assert_not_called()

    @patch('raspi_chan.keyword_search.search',return_value=[])
    def test_chance_reload(self,search):
        k.FILE.write_text('@percent=20\n花びら\n花びら\n')
        with patch('raspi_chan.keyword_search.random.random',return_value=.21):
            k.discover()
        search.assert_not_called()
        k.FILE.write_text('@percent=100\n野菜\n')
        k.discover()
        search.assert_called_once_with('野菜')

    def test_keyword_frame(self):
        import screen
        from concurrent.futures import Future
        done=Future()
        done.set_result(k.KeywordText('東京スカイツリーの高さは634m。'))
        stop = Event()
        def present(data):
            self.assertEqual(len(data),1280*720*2)
            stop.set()
        with patch.object(screen,'STOP',stop), patch.object(screen,'active',return_value=True), \
             patch.object(screen,'recall',return_value=[]), patch.object(screen,'remember') as remember, \
             patch.object(screen,'Disposition'), patch.object(screen,'ThreadPoolExecutor') as pool:
            pool.return_value.submit.return_value = done
            screen.Disposition.return_value.until = 0
            screen.show(present,60,'1.5',True)
            remember.assert_called_once_with([],done.result())
