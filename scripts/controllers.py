import json
import subprocess
import yaml
from config import ROOT, kube, require
from fetch import artifact, image, pinned
from resources import apply, namespace, service


def docs(data):
    return [x for x in yaml.load_all(data, Loader=yaml.CSafeLoader) if x]


def install(file, default=None):
    raw = pinned(artifact(file+".yaml").read_text())
    objects = docs(raw)
    for kind in ("Namespace","CustomResourceDefinition"):
        for obj in objects:
            if obj["kind"]==kind:
                apply(obj)
                if kind!="Namespace":
                    kube("wait","crd/"+obj["metadata"]["name"],"--for=condition=Established","--timeout=90s")
    apply(raw.encode(),default)
    for obj in objects:
        if obj["kind"] in ("Deployment","StatefulSet"):
            ns = obj["metadata"].get("namespace",default)
            kube("-n",ns,"rollout","status",obj["kind"].lower()+"/"+obj["metadata"]["name"],
                 "--timeout=240s",timeout=250)


def dashboard():
    ns = "tekton-pipelines"
    service(ns,"tekton-dashboard",9097)
    for verb,resource in (("create","pipelineruns.tekton.dev"),("delete","taskruns.tekton.dev")):
        try:
            result = kube("auth","can-i",verb,resource,"-n","ci","--as=system:serviceaccount:"+ns+":tekton-dashboard")
        except subprocess.CalledProcessError as ex:
            result = ex.stdout
        require(result.strip()==b"no","Cannot verify read-only Dashboard")


def tekton():
    namespace("ci")
    for name in ("pipeline","triggers","interceptors","dashboard"):
        install(name)
        if name in ("pipeline","triggers","interceptors"):
            svc = {"pipeline":"tekton-pipelines-webhook","triggers":"tekton-triggers-webhook",
                   "interceptors":"tekton-triggers-core-interceptors"}[name]
            kube("-n","tekton-pipelines","wait","endpoints/"+svc,
                 "--for=jsonpath={.subsets[0].addresses[0].ip}","--timeout=90s")
    for name in ("cel","github"):
        kube("get","clusterinterceptors.triggers.tekton.dev",name)
    for name in ("pipelineruns.tekton.dev","eventlisteners.triggers.tekton.dev"):
        versions = json.loads(kube("get","crd",name,"-ojson"))["spec"]["versions"]
        print(name,[v["name"] for v in versions if v["served"]])
    kube("explain","pipelinerun.spec.taskRunSpecs.serviceAccountName","--api-version=tekton.dev/v1")
    dashboard()
    probe = (ROOT/"deploy/tekton/smoke.yaml").read_text().replace("BUSYBOX",image("busybox")).encode()
    kube("create","--dry-run=server","-f","-",data=probe)
    run = kube("create","-f","-","-oname",data=probe).decode().strip()
    print(run,flush=True)
    kube("-n","ci","wait",run,"--for=condition=Succeeded","--timeout=150s")
    print("OK Tekton admission and execution")


if __name__ == "__main__":
    try:
        tekton()
    except subprocess.CalledProcessError:
        print(kube("-n","ci","get","events","--field-selector=type=Warning",
                   "-ocustom-columns=OBJECT:.involvedObject.name,REASON:.reason").decode())
        raise
