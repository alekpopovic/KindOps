import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from policy import ZERO, changed, build_input


def checkout(url,revision,before,dest):
    if revision==ZERO or not all(re.fullmatch("[a-f0-9]{40}",s) for s in (revision,before)):
        raise ValueError("Invalid Git range")
    dest.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        helper = Path(tmp)/"askpass"
        helper.write_text('#!/bin/sh\ncase "$1" in *Username*) echo x-access-token;; *) cat /reader/token;; esac\n')
        helper.chmod(0o700)
        env = dict(PATH=os.environ["PATH"], HOME=tmp, GIT_CONFIG_NOSYSTEM="1",
                   GIT_TERMINAL_PROMPT="0",GIT_ASKPASS=str(helper))
        def git(*args):
            return subprocess.check_output(["git","-c","core.hooksPath=/dev/null",*args],
                    env=env,cwd=dest,timeout=100).strip()
        git("init","-q","-b","main")
        git("fetch","--no-tags",url,"refs/heads/main")
        git("merge-base","--is-ancestor",revision,"FETCH_HEAD")
        build = before==ZERO or any(map(build_input,changed(dest/".git",before,revision)))
        if build:
            git("checkout","-q","--detach",revision)
            if git("rev-parse","HEAD").decode()!=revision:
                raise RuntimeError("Revision mismatch")
        shutil.rmtree(dest/".git")
        return "yes" if build else "no"


if __name__=="__main__":
    repo = os.environ["SOURCE"]
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+",repo) or ".." in repo:
        raise ValueError("Invalid repository")
    result = checkout("https://github.com/"+repo+".git",os.environ["REVISION"],
                      os.environ["BEFORE"],Path("/workspace/source/repo"))
    Path(os.environ["RESULT"]).write_text(result)
