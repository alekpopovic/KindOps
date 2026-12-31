import json
import subprocess
import uuid
from config import STATE, PACKAGE, base, guard, kube, private, require, save_once, uid
from fetch import LOCK, image


def ensure():
    private(STATE, True)
    cfg = STATE/"kubeconfig"
    marker = STATE/"cluster.uid"
    names = subprocess.check_output(["docker","ps","-a","--format","{{.Names}}"],text=True).splitlines()
    if "kindops-control-plane" in names:
        require(marker.is_file() and cfg.is_file(), "Refusing foreign kindops cluster")
        guard()
        return
    require(not any(p.exists() or p.is_symlink() for p in (cfg,marker)), "Investigate stale cluster state")
    require(subprocess.check_output(["kind","version"],text=True).split()[1]==LOCK["kind"],"Wrong kind version")
    subprocess.run(["kind","create","cluster","--name","kindops","--retain","--wait","180s",
                    "--config",PACKAGE/"starter/kind.yaml","--kubeconfig",cfg,
                    "--image",image("kindest/node")],check=True,timeout=900)
    save_once("cluster.uid",uid(base()).encode())
    guard()


def smoke():
    nodes = json.loads(kube("get","nodes","-ojson"))["items"]
    require([n["metadata"]["name"] for n in nodes]==["kindops-control-plane"],"Unexpected node set")
    name = "storage-"+uuid.uuid4().hex[:10]
    claim = dict(apiVersion="v1",kind="PersistentVolumeClaim",metadata=dict(name=name),
                 spec=dict(accessModes=["ReadWriteOnce"],resources={"requests":{"storage":"32Mi"}}))
    pod = dict(apiVersion="v1",kind="Pod",metadata=dict(name=name),
               spec=dict(restartPolicy="Never",volumes=[dict(name="data",persistentVolumeClaim=dict(claimName=name))],
                         containers=[dict(name="probe",image=image("busybox"),command=["touch","/data/ok"],
                                          volumeMounts=[dict(name="data",mountPath="/data")])]))
    created = []
    try:
        for obj in (claim,pod):
            created.append(kube("-n","default","create","-f","-","-oname",data=json.dumps(obj).encode()).decode().strip())
        kube("-n","default","wait","--for=jsonpath={.status.phase}=Bound",created[0],"--timeout=120s")
        kube("-n","default","wait","--for=jsonpath={.status.phase}=Succeeded",created[1],"--timeout=120s")
        print("OK single node and writable PVC")
    finally:
        if created:
            kube("-n","default","delete",*reversed(created),"--timeout=90s")


if __name__ == "__main__":
    ensure()
    smoke()
