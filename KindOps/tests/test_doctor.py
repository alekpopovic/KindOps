import contextlib
import io
import socket
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
import doctor


class Checks(unittest.TestCase):
    def test_collision_and_missing_docker(self):
        with socket.socket() as listener, patch.object(doctor.shutil, "which",
                side_effect=lambda name: name != "docker"), patch.object(doctor, "output", return_value=""):
            listener.bind(("127.0.0.1",0))
            listener.listen()
            with patch.object(doctor,"PORTS",{listener.getsockname()[1]:None}), contextlib.redirect_stdout(io.StringIO()) as log:
                self.assertEqual(doctor.main(),1)
                self.assertIn("collision",log.getvalue())
                self.assertIn("FAIL docker install docker",log.getvalue())

    def test_owned_mapping(self):
        with patch.object(Path,"is_file",return_value=True), patch.object(doctor,"output",
                side_effect=["kindops","127.0.0.1:30443"]):
            self.assertTrue(doctor.owned(30443))
