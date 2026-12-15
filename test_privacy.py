import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from private_io import save_json, run_prompt
import screen
import web_search


class PrivacyTests(unittest.TestCase):
    def test_no_prompt_in_arguments(self):
        message = "非公開のテスト文"
        def check(args, **kwargs):
            self.assertNotIn(message, ' '.join(args))
            self.assertEqual(os.read(kwargs['pass_fds'][0], 1024).decode(), message)
        with patch('private_io.subprocess.run', side_effect=check):
            run_prompt(['cli'],message,1)

    def test_file_mode_and_symlink(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/'history.json'
            other = Path(root)/'other'
            other.write_text('original')
            path.symlink_to(other)
            save_json(path,['sample'])
            self.assertEqual(other.read_text(),'original')
            self.assertEqual(path.stat().st_mode & 0o777,0o600)
            self.assertEqual(json.loads(path.read_text()),['sample'])

    def test_default_offline(self):
        with patch('sys.argv',['screen.py']), patch('screen.private_display'), patch('screen.show') as show, patch('screen.signal.signal'), patch('screen.fcntl.flock'), patch('builtins.open'):
            screen.main()
            self.assertFalse(show.call_args.args[-1])

    def test_cli_command_block(self):
        with self.assertRaises(ValueError):
            web_search.generate('/read example')

    def test_redirect_block(self):
        self.assertIsNone(web_search.NoRedirect().redirect_request())
