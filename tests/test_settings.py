from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from raspi_chan.private_io import prepare_data, HISTORY
from raspi_chan.settings import Settings, load_settings
import screen


class SettingsTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / 'config.toml'

    def test_defaults(self):
        self.assertEqual(load_settings(self.path), Settings())
        self.assertEqual(load_settings(Path(__file__).resolve().parents[1] / 'config.example.toml'), Settings())
        with patch('screen.load_settings', return_value=Settings()):
            self.assertTrue(screen.parse_options(['--web'])[0].web)

    def test_local_and_overrides(self):
        self.path.write_text('[display]\nwake_hour=10\nsleep_hour=24\ninterval_seconds=90\n'
                             '[web]\nenabled=true\nsearch_interval_minutes=45\n'
                             '[llm]\nmodel="0.5"\n[character]\nname="双葉"')
        s = load_settings(self.path)
        self.assertEqual([h for h in range(24) if screen.active(h,s)], list(range(10,24)))
        with patch('screen.load_settings', return_value=s):
            args, _ = screen.parse_options([])
            self.assertEqual((args.web,args.model,args.seconds), (True,'0.5',90))
            args, _ = screen.parse_options(['--offline','--seconds','60','--model','1.5'])
            self.assertEqual((args.web,args.model,args.seconds), (False,'1.5',60))

    def test_invalid(self):
        for raw in ('[web]\nenabled="false"', '[web]\nenabled=1', '[display]\nwake_hour=22',
                    '[web]\nsearch_interval_minutes=0', '[llm]\nmodel="../x"', '[typo]', '['):
            self.path.write_text(raw)
            with self.assertRaises(ValueError):
                load_settings(self.path)

    def test_history(self):
        data = self.root / 'data'
        for name in HISTORY:
            (self.root/name).write_text('[]')
        prepare_data(data)
        prepare_data(data)
        self.assertEqual(data.stat().st_mode & 0o777, 0o700)
        for name in HISTORY:
            self.assertFalse((self.root/name).exists())
            self.assertEqual((data/name).read_text(), '[]')
            self.assertEqual((data/name).stat().st_mode & 0o777, 0o600)
        (self.root/HISTORY[0]).write_text('other')
        with self.assertRaises(ValueError):
            prepare_data(data)
        self.assertEqual((data/HISTORY[0]).read_text(), '[]')
        self.assertEqual((self.root/HISTORY[0]).read_text(), 'other')
