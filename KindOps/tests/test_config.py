import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
import config as c


class Config(unittest.TestCase):
    def test_values(self):
        valid = dict(source="org/app", branch="main", registry="harbor.test:30443",
                     image="lab/demo", bot_login="app[bot]", bot_id=42, domain="app.example.org")
        c.validate(valid)
        for error in (dict(source="org/.."),dict(source="../app"),dict(domain="a/../b"),
                      dict(branch="next"),dict(gitops="org/app"),dict(bot_id=True),dict(bot_login="app")):
            with self.assertRaises(SystemExit):
                c.validate(valid | error)

    def test_state(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(c,"STATE",Path(tmp)):
            c.init()
            key = Path(tmp)/"webhook.secret"
            digest = hashlib.sha256(key.read_bytes()).digest()
            c.init()
            self.assertTrue(digest == hashlib.sha256(key.read_bytes()).digest())
            key.chmod(0o644)
            with self.assertRaises(SystemExit):
                c.init()
            c.save_once("kubeconfig", b"")
            with patch.object(c.subprocess,"check_output",return_value=b'{"current-context":"other"}'):
                with self.assertRaises(SystemExit):
                    c.guard(Path(tmp))
