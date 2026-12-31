import shutil
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from config import ROOT, STATE
from overlay import FILE, render, pair


class Overlay(unittest.TestCase):
    def test_missing(self):
        with self.assertRaises(ValueError):
            pair("")

    def test_digest(self):
        tool = STATE/"bin/kustomize"
        if not tool.exists():
            self.skipTest("make fetch first")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            shutil.copytree(ROOT/"kubernetes",path/"kubernetes")
            text = (path/FILE).read_text()
            (path/FILE).write_text(text.replace(pair(text)[1],"sha256:"+"b"*64))
            self.assertIn("demo@sha256:"+"b"*64,render(path,tool))

    def test_sync_gate(self):
        from sync import initial
        import yaml
        text=(ROOT/FILE).read_text()
        revision,digest=pair(text)
        with self.assertRaises(SystemExit):
            initial(text.replace(digest,"sha256:"+"0"*64))
        app=yaml.safe_load((ROOT/"argocd/application.yaml").read_bytes())
        self.assertFalse(app["spec"]["syncPolicy"]["automated"]["enabled"])
        self.assertEqual(app["spec"]["source"]["targetRevision"],"main")
