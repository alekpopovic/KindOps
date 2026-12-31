import json
import sys
from config import STATE, private, kube, require, config
from verify import fresh, git, FILE, initial, rollout, get, ids, current, wait


def diagnose():
    for name in ("ca.crt","cluster.uid","webhook.secret","source.git"):
        print(name,"present" if (STATE/name).exists() else "missing")
    for ns in ("ci","demo","harbor","argocd","tekton-pipelines"):
        print(ns)
        for resource,columns in [
            ("pods","NAME:.metadata.name,PHASE:.status.phase,WAIT:.status.containerStatuses[*].state.waiting.reason"),
            ("events","OBJECT:.involvedObject.name,REASON:.reason")]:
            print(kube("-n",ns,"get",resource,"-ocustom-columns="+columns).decode())
    print(kube("-n","ci","get","pipelineruns","-ocustom-columns=NAME:.metadata.name,REASON:.status.conditions[*].reason").decode())


def check(mode):
    old=json.loads(private(STATE/"baseline.json").read_bytes())
    tip=fresh(config()["source"])
    runs=get("ci","pipelineruns")["items"]
    revision,digest=initial(git("show",tip+":"+str(FILE)))
    if mode=="rollback":
        require(git("diff","--name-only",old["tip"],tip)==str(FILE),"Expected only overlay rollback")
        require(ids(runs)==set(old["runs"]),"Unexpected run during rollback")
        require(get("argocd","application","demo")["spec"]["syncPolicy"]["automated"]["selfHeal"],
                "Restore self-heal")
        old["sets"]=[]
        rollout(old,revision,digest,tip)
    else:
        require(initial(git("show",old["tip"]+":"+str(FILE)))==(revision,digest),"Desired state advanced")
        pods,_=current()
        require(ids(pods)==set(old["pods"]),"Pod set changed")
        added=[run for run in runs if run["metadata"]["uid"] not in old["runs"]]
        if mode=="failure":
            require(len(added)==1 and any(c["type"]=="Succeeded" and c["status"]=="False"
                    for c in added[0]["status"]["conditions"]),"Expected one failed run")
        else:
            require(not added,"Unexpected run")
        for pod in pods:
            require(any(c["type"]=="Ready" and c["status"]=="True" for c in pod["status"]["conditions"]),
                    "Old pod unavailable")
            require(kube("get","--raw","/api/v1/namespaces/demo/pods/"+pod["metadata"]["name"]+
                         ":8080/proxy/version").decode().strip()==revision,"Wrong old revision")
    print("OK",mode,revision,digest)


if __name__=="__main__":
    if sys.argv[1]=="diagnose":
        diagnose()
    else:
        wait(lambda:check(sys.argv[1]))
