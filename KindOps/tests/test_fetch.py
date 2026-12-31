import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
import fetch


class Lock(unittest.TestCase):
    def test_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"fixture"
            path.write_bytes(b"original")
            path.chmod(0o600)
            expected = hashlib.sha256(path.read_bytes()).hexdigest()
            fetch.checked(path,expected)
            path.write_bytes(b"changed")
            with self.assertRaises(SystemExit):
                fetch.checked(path,expected)

    def test_digest(self):
        node = fetch.image("kindest/node")
        self.assertEqual(fetch.pinned(node),node)
        self.assertRegex(node,"@sha256:[0-9a-f]{64}$")
