import re
import subprocess
from config import ROOT, STATE, require
from fetch import LOCK, artifact
from overlay import render, FILE, pair


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()


def audit():
    require(git("branch","--show-current")=="main","Use main")
    require(len(git("remote").splitlines())<=1,"Use a single remote")
    files=git("ls-files","-z").split("\0")
    forbidden=re.compile(r"(^|/)(\.local/|\.env$|kubeconfig$)|\.(token|key|pem|secret|kubeconfig)$")
    for name in filter(None,files):
        require(not forbidden.search(name),"Sensitive tracked path "+name)
        path=ROOT/name
        if path.suffix in (".md",".yaml",".py",".sh",".json",".go") and path.is_file():
            text=path.read_text()
            require(not re.search("-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----",text),
                    "Private key in "+name)
            if name.startswith(("tekton/","kubernetes/","argocd/","deploy/")):
                require(not re.search(r"OWNER/|YOUR-DOMAIN|:latest\b|image: [A-Z_]+$",text,re.M),
                        "Unresolved template in "+name)
    for name in LOCK["files"]:
        artifact(name)
    render(ROOT,STATE/"bin/kustomize")
    revision,digest=pair((ROOT/FILE).read_text())
    if not int(revision,16) or not int(digest[7:],16):
        print("BLOCKED live sync requires a real promoted revision and digest")
    print("OK tracked path, private-key marker, release and manifest checks")


if __name__=="__main__":
    audit()
