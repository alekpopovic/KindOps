import subprocess
from config import ROOT, kube, require
from resources import apply, namespace


def check(sa,verb,resource,expected):
    try:
        response = kube("auth","can-i",verb,resource,"-n","ci","--as=system:serviceaccount:ci:"+sa)
    except subprocess.CalledProcessError as err:
        response = err.stdout
    require(response.strip()==expected, f"Unexpected access for {sa} {verb} {resource}")


if __name__=="__main__":
    for ns in ("ci","demo"):
        namespace(ns)
    apply((ROOT/"deploy/rbac/access.yaml").read_bytes())
    for sa in ("listener","checkout","build","publisher"):
        for verb,resource in (("patch","deployments.apps"),("list","secrets"),("*","*"),
                              ("get","secrets/promoter"),("create","taskruns.tekton.dev")):
            check(sa,verb,resource,b"no")
        for verb,resource in (("get","secrets/github-hook"),("create","pipelineruns.tekton.dev"),
                              ("get","clusterinterceptors.triggers.tekton.dev")):
            check(sa,verb,resource,b"yes" if sa=="listener" else b"no")
    print("OK access matrix")
