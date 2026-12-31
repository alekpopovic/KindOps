import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
import cluster


class Cluster(unittest.TestCase):
    def test_existing(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(cluster,"STATE",Path(tmp)), patch.object(
                cluster.subprocess,"check_output",return_value="kindops-control-plane\n"), patch.object(
                cluster,"guard") as guard, patch.object(cluster.subprocess,"run") as create:
            with self.assertRaises(SystemExit):
                cluster.ensure()
            for name in ("cluster.uid","kubeconfig"):
                (Path(tmp)/name).touch()
            cluster.ensure()
            guard.assert_called_once()
            create.assert_not_called()
