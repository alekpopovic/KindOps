from pathlib import Path
import unittest
from starter.policy import EXCLUDED, MANIFEST, build_input


class Demo(unittest.TestCase):
    def test_context(self):
        root = Path(__file__).resolve().parents[2]
        self.assertEqual(set((root/".dockerignore").read_text().splitlines()),
                         {x.decode().rstrip("/") for x in EXCLUDED}|{".git",".local","README.md"})
        self.assertFalse(build_input(MANIFEST.encode()))
        self.assertTrue(build_input(b"src/main.go"))
