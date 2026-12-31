import json
import os
import subprocess
import sys
import time
from config import STATE, config, kube, private, require
from sync import fresh, git, initial, FILE
from digest import verify, HOST
from overlay import IMAGE
from pipeline import manual


def get(ns,*args):
    return json.loads(kube("-n",ns,"get",*args,"-ojson"))


def current():
    def matching(kind):
        return get("demo",kind,"-l","app=demo")["items"]
    return matching("pods"),matching("replicasets")


def ids(items):
    return {x["metadata"]["uid"] for x in items}


def baseline():
    pods,sets=current()
    require(len(pods)==2,"Wait for stable baseline")
    data=dict(pods=sorted(ids(pods)),sets=sorted(ids(sets)),
              tip=fresh(config()["source"]),runs=sorted(ids(get("ci","pipelineruns")["items"])))
    path=STATE/"baseline.json"
    if path.exists():
        private(path)
    path.write_text(json.dumps(data))
    print("Baseline saved",data["tip"])


def check_pods(pods,sets,old,revision,digest):
    if len(pods)!=2 or ids(pods).intersection(old["pods"]):
        raise ValueError("Old or missing pods")
    newsets=ids(sets)-set(old["sets"])
    for pod in pods:
        meta=pod["metadata"]
        if meta.get("deletionTimestamp") or not newsets.intersection({ref["uid"] for ref in meta["ownerReferences"]}):
            raise ValueError("Waiting for new ReplicaSet")
        container=next(c for c in pod["spec"]["containers"] if c["name"]=="demo")
        if container["image"]!=IMAGE+"@"+digest or not any(
                c["type"]=="Ready" and c["status"]=="True" for c in pod["status"]["conditions"]):
            raise ValueError("Unexpected image or readiness")
        url="/api/v1/namespaces/demo/pods/"+meta["name"]+":8080/proxy/version"
        if kube("get","--raw",url).decode().strip()!=revision:
            raise ValueError("Wrong service revision")
    endpoints=get("demo","endpointslices","-l","kubernetes.io/service-name=demo")["items"]
    ready={e["targetRef"]["uid"] for s in endpoints for e in s["endpoints"] if e["conditions"]["ready"]}
    if ready!=ids(pods):
        raise ValueError("EndpointSlice mismatch")


def rollout(old,revision,digest,commit):
    app=get("argocd","application","demo")["status"]
    synced=app["sync"]["revision"]
    if app["sync"]["status"]!="Synced" or app["health"]["status"]!="Healthy":
        raise ValueError("Argo pending")
    git("merge-base","--is-ancestor",commit,synced)
    if initial(git("show",synced+":"+str(FILE)))!=(revision,digest):
        raise ValueError("Argo revision does not contain promotion")
    dep=get("demo","deployment","demo")
    status=dep["status"]
    if status["observedGeneration"]!=dep["metadata"]["generation"] or any(
            status.get(key)!=2 for key in ("replicas","readyReplicas","updatedReplicas","availableReplicas")):
        raise ValueError("Deployment incomplete")
    check_pods(*current(),old,revision,digest)


def check(old,revision):
    runs=get("ci","pipelineruns")["items"]
    def matches(sha):
        return [r for r in runs if any(p["name"]=="revision" and p["value"]==sha
                                      for p in r["spec"].get("params",[]))]
    if len(matches(revision))!=1:
        raise ValueError("Expected exactly one source run")
    run=matches(revision)[0]
    if run["metadata"]["uid"] in old["runs"] or run["metadata"]["name"]!="push-"+revision:
        raise ValueError("Expected new webhook run")
    cond=next(c for c in run["status"]["conditions"] if c["type"]=="Succeeded")
    require(cond["status"]!="False","Pipeline failed")
    if cond["status"]!="True":
        raise ValueError("Pipeline pending")
    results={r["name"]:r["value"] for r in run["status"]["results"]}
    digest=results["IMAGE_DIGEST"]
    auth=json.loads(private(STATE/"lab-reader.json").read_bytes())["auths"][HOST]["auth"]
    verify(revision,digest,auth,STATE/"ca.crt")
    tip=fresh(config()["source"])
    git("merge-base","--is-ancestor",old["tip"],revision)
    git("merge-base","--is-ancestor",revision,tip)
    subject=f"chore(deploy): update image to {revision} [skip ci]"
    commits=[line.split(" ",1)[0] for line in git("log","--format=%H %s",revision+".."+tip).splitlines()
             if line.endswith(" "+subject) and line[41:]==subject]
    if len(commits)!=1 or matches(commits[0]):
        raise ValueError("Missing, duplicated or recursive promotion")
    commit=commits[0]
    require(git("diff","--name-only",commit+"^",commit)==str(FILE) and
            initial(git("show",commit+":"+str(FILE)))==(revision,digest),"Unexpected promotion")
    rollout(old,revision,digest,commit)
    print("OK source",revision,"digest",digest,"promotion",commit)


def wait(fn):
    deadline=time.monotonic()+2100
    while True:
        try:
            return fn()
        except (KeyError,ValueError,StopIteration,subprocess.CalledProcessError) as err:
            if time.monotonic()>=deadline:
                raise SystemExit("Timeout at "+str(err)) from None
            time.sleep(10)


if __name__=="__main__":
    if sys.argv[1]=="baseline":
        baseline()
    else:
        revision=os.environ.get("REVISION","")
        manual(revision)
        old=json.loads(private(STATE/"baseline.json").read_bytes())
        wait(lambda:check(old,revision))
