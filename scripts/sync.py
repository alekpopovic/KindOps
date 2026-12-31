import subprocess
import json
import yaml
from config import ROOT, STATE, private, config, require
from resources import apply, secret
from overlay import FILE, pair
from digest import verify, HOST


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT,timeout=60).decode().strip()


def fresh(source):
    url="https://github.com/"+source+".git"
    require(git("remote","get-url","origin") in (url,"git@github.com:"+source+".git"),"Check origin")
    git("fetch","--no-tags","origin","refs/heads/main")
    return git("rev-parse","FETCH_HEAD")


def initial(text):
    revision,digest=pair(text)
    require(int(revision,16) and int(digest[7:],16),"Wait for first real promotion")
    return revision,digest


if __name__=="__main__":
    source=config()["source"]
    url="https://github.com/"+source+".git"
    tip=fresh(source)
    revision,digest=initial(git("show",tip+":"+str(FILE)))
    git("merge-base","--is-ancestor",revision,tip)
    auth=json.loads(private(STATE/"lab-reader.json").read_bytes())["auths"][HOST]["auth"]
    verify(revision,digest,auth,STATE/"ca.crt")
    def load(name):
        obj=(ROOT/"argocd"/name).read_text()
        return yaml.safe_load(obj.replace("https://github.com/alekpopovic/KindOps.git",url))
    apply(load("project.yaml"))
    if (STATE/"argo.token").exists():
        secret("argocd","demo-repository",{"type":b"git","url":url.encode(),"username":b"x-access-token",
               "password":private(STATE/"argo.token").read_bytes().strip(),"project":b"demo"},
               labels={"argocd.argoproj.io/secret-type":"repository"})
    app=load("application.yaml")
    app["spec"]["syncPolicy"]["automated"]["enabled"]=True
    require(fresh(source)==tip,"Main moved, recheck before enabling")
    apply(app)
    print("Enabled sync at",tip)
