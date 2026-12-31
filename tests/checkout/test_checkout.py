import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
root = Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/"scripts"),str(root/"KindOps/starter")]
from checkout import checkout, ZERO


class Checkout(unittest.TestCase):
    def test_exact(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            def git(*args):
                return subprocess.check_output(["git","-c","user.name=Fixture","-c","user.email=test@example.org",
                                                *args],cwd=repo).decode().strip()
            git("init","-q","-b","main")
            def commit(name,text):
                (repo/name).write_text(text)
                git("add",name)
                git("commit","-qm",text)
                return git("rev-parse","HEAD")
            a=commit("src","A")
            b=commit("src","B")
            c=commit("README.md","docs")
            dest=repo/"first"
            self.assertEqual(checkout(str(repo),a,ZERO,dest),"yes")
            self.assertEqual((dest/"src").read_text(),"A")
            self.assertEqual(list(dest.iterdir()),[dest/"src"])
            self.assertEqual(checkout(str(repo),c,b,repo/"skip"),"no")
            with self.assertRaises(ValueError):
                checkout(str(repo),"bad",ZERO,repo/"bad")
            with self.assertRaises(subprocess.CalledProcessError):
                checkout(str(repo),"f"*40,ZERO,repo/"missing")
