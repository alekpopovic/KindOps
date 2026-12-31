import sys
import shutil
import subprocess
import unittest
import tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/x) for x in ("scripts/promote","scripts","KindOps/starter")]
from publish import publish, FILE

tool=ROOT/"KindOps/.local/bin/kustomize"


@unittest.skipUnless(tool.exists(),"make fetch first")
class Promotion(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work=Path(tmp.name)/"work"
        self.bare=Path(tmp.name)/"remote"
        self.work.mkdir()
        self.git("init","-q","-b","main")
        self.git("init","-q","--bare","-b","main",self.bare)
        shutil.copytree(ROOT/"kubernetes",self.work/"kubernetes")
        self.a=self.commit("src","A")

    def git(self,*args):
        return subprocess.check_output(["git","-c","user.name=Test","-c","user.email=test@example.org",*args],
                                       cwd=self.work,stderr=subprocess.DEVNULL).decode().strip()

    def commit(self,name,data):
        (self.work/name).write_text(data)
        self.git("add",".")
        self.git("commit","-qm","fixture")
        self.git("push",self.bare,"main")
        return self.git("rev-parse","HEAD")

    def run_build(self,push=None):
        return publish(str(self.bare),self.a,"sha256:"+"f"*64,tool,"test[bot]",push=push)

    def test_old(self):
        self.commit("src","B")
        self.assertEqual(self.run_build(),"stale")

    def test_overlay(self):
        self.commit(FILE,(self.work/FILE).read_text()+"\n")
        self.assertEqual(self.run_build(),"stale")

    def test_promotion(self):
        self.commit("README.md","docs")
        self.assertEqual(self.run_build(),"promoted")
        self.assertEqual(self.run_build(),"unchanged")
        self.git("fetch",self.bare,"main")
        self.assertEqual(self.git("log","-1","--format=%s","FETCH_HEAD"),
                         "chore(deploy): update image to "+self.a+" [skip ci]")
        self.assertEqual(self.git("diff","--name-only","HEAD","FETCH_HEAD"),str(FILE))

    def test_denial(self):
        def denied(*args):
            raise subprocess.CalledProcessError(1,args)
        with self.assertRaises(SystemExit):
            self.run_build(denied)

    def test_lost_response(self):
        def lost(*args):
            self.assertEqual(self.run_build(),"promoted")
            raise subprocess.TimeoutExpired("push",1)
        self.assertEqual(self.run_build(lost),"unchanged")
