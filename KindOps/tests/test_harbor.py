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

    def test_dollar_sign(self):
        import registry
        import json
        import base64
        data = json.loads(registry.docker_config("robot$lab+builder","dummy"))
        self.assertEqual(base64.b64decode(data["auths"]["harbor.test:30443"]["auth"]),
                         b"robot$lab+builder:dummy")
