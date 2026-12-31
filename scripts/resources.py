import base64
import json
import subprocess
from config import STATE, kube, private, require


def apply(obj, ns=None):
    data = obj if isinstance(obj,bytes) else json.dumps(obj).encode()
    args = ["-n",ns] if ns else []
    try:
        kube(*args,"apply","--server-side","--field-manager=kindops","-f","-",data=data,sensitive=isinstance(obj,dict) and obj.get("kind")=="Secret")
    except subprocess.CalledProcessError:
        raise SystemExit("Apply failed, check admission and field ownership") from None


def namespace(ns):
    apply(dict(apiVersion="v1",kind="Namespace",metadata=dict(name=ns)))


def secret(ns,name,values,kind="Opaque",labels=None):
    data = {k:base64.b64encode(v).decode() for k,v in values.items()}
    apply(dict(apiVersion="v1",kind="Secret",metadata=dict(name=name,namespace=ns,labels=labels or {}),
               type=kind,data=data))


def tls(ns,name,host):
    secret(ns,name,{"tls."+ext:private(STATE/(host+"."+ext)).read_bytes()
                    for ext in ("crt","key")},"kubernetes.io/tls")


def service(ns,name,port):
    spec = json.loads(kube("-n",ns,"get","svc",name,"-ojson"))["spec"]
    require(spec["type"]=="ClusterIP" and not spec.get("externalIPs") and
            port in [p["port"] for p in spec["ports"]], "Unexpected service "+name)
