import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
import harbor


class Harbor(unittest.TestCase):
    def test_wrong_realm(self):
        with patch.object(harbor,"api",side_effect=[{"status":"healthy"},[]]), patch.object(
                harbor,"request",side_effect=[(200,{},b"<html>"),(401,{},b"")]):
            with self.assertRaises(SystemExit):
                harbor.check()
