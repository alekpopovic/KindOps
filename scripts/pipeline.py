import json
import os
import re
import sys
import time
import yaml
from config import ROOT, STATE, PACKAGE, kube, config, private, require
from fetch import LOCK
from resources import secret, apply


def cm(name,data):
    apply(dict(apiVersion="v1",kind="ConfigMap",metadata=dict(namespace="ci",name=name),data=data))


def install():
    c=config()
    key=private(STATE/"app.key").read_bytes()
    app=private(STATE/"app.id").read_bytes().strip()
    require(app.isdigit() and key,"Missing App credentials")
    secret("ci","promoter",{"id":app,"key":key})
    if (STATE/"checkout.token").exists():
        secret("ci","source-reader",{"token":private(STATE/"checkout.token").read_bytes().strip()})
    cm("release-settings",{"source":c["source"]})
    cm("registry-ca",{"ca.crt":private(STATE/"ca.crt").read_text()})
    code = ROOT/"scripts"
    policy = (PACKAGE/"starter/policy.py").read_text()
    cm("checkout-code",{"policy.py":policy,"checkout.py":(code/"checkout.py").read_text()})
    cm("digest-code",{"digest.py":(code/"digest.py").read_text()})
    c["kustomize"]=LOCK["files"]["kustomize.tgz"]
    files = [code/x for x in ("digest.py","overlay.py","promote/app.py","promote/publish.py")]
    cm("promoter-code",{f.name:f.read_text() for f in files}|{"policy.py":policy,"settings.json":json.dumps(c)})
    for file in [*sorted((ROOT/"tekton/tasks").glob("*.yaml")),ROOT/"tekton/pipelines/build-release.yaml"]:
        apply(file.read_bytes())


def manual(revision):
    require(re.fullmatch("[a-f0-9]{40}",revision) and int(revision,16),"Set REVISION to a full commit SHA")
    obj=yaml.safe_load((ROOT/"tekton/pipelines/manual.yaml").read_text())
    obj["spec"]["params"][0]["value"]=revision
    return obj


def run():
    obj=manual(os.environ.get("REVISION",""))
    config()
    name=kube("create","-f","-","-oname",data=json.dumps(obj).encode()).decode().strip()
    print(name,flush=True)
    deadline=time.monotonic()+1900
    while time.monotonic()<deadline:
        status=json.loads(kube("-n","ci","get",name,"-ojson")).get("status",{})
        for condition in status.get("conditions",[]):
            if condition["type"]=="Succeeded" and condition["status"]!="Unknown":
                require(condition["status"]=="True","Run failed "+condition["reason"])
                results={x["name"]:x["value"] for x in status.get("results",[])}
                require(results.get("promotion") in ("promoted","unchanged"),"Check skipped or stale promotion")
                print(results["IMAGE_DIGEST"],results["promotion"])
                return
        time.sleep(6)
    raise SystemExit("Timed out, inspect run before retry")


if __name__=="__main__":
    if sys.argv[1]=="install":
        install()
    else:
        run()
