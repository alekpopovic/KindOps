import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
import digest


class Digest(unittest.TestCase):
    def test_format(self):
        good="sha256:"+"a"*64
        self.assertEqual(digest.validated(good),good)
        for bad in [None,good.upper(),good+"\n",good[:-1]]:
            with self.assertRaises(ValueError):
                digest.validated(bad)

    def test_bad_robot(self):
        with patch.object(digest.ssl,"create_default_context"), patch.object(
                digest.http.client,"HTTPSConnection") as connection:
            connection.return_value.getresponse.return_value.status=401
            with self.assertRaises(SystemExit):
                digest.verify("a"*40,"sha256:"+"b"*64,"fixture","ca")
