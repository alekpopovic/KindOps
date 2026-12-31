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

    def test_dns_refresh(self):
        from trust import core
        old = ".:53 {\n    forward . /etc/resolv.conf\n}\n"
        new = core(old,"10.1.1.1")
        self.assertEqual(core(new,"10.1.1.2"),core(old,"10.1.1.2"))
        self.assertIn("fallthrough",new)
        self.assertTrue(new.endswith(old.split("\n",1)[1]))

    def test_destroy_foreign(self):
        import lifecycle
        with patch.dict(lifecycle.os.environ,CONFIRM="delete-kindops-data"), patch.object(
                lifecycle,"guard",side_effect=SystemExit("foreign")),patch.object(
                lifecycle.subprocess,"run") as run,patch.object(lifecycle,"down") as down:
            with self.assertRaises(SystemExit):
                lifecycle.destroy()
            run.assert_not_called()
            down.assert_not_called()
