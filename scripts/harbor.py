import base64
import http.client
import json
import secrets
import ssl
import subprocess
from config import STATE, ROOT, private, require, save_once, helm, kube
from fetch import artifact
from resources import namespace, tls

HOST = "harbor.test:30443"


def values():
    token = lambda: secrets.token_hex(16)
    obj = dict(harborAdminPassword=token(),secretKey=secrets.token_hex(8),
               core=dict(secret=token(),xsrfKey=token()),jobservice=dict(secret=token()),
               registry=dict(secret=token(),credentials=dict(username="harbor_registry_user",password=token())),
               database=dict(internal=dict(password=token())))
    return save_once("harbor.json",json.dumps(obj).encode())


def request(path, method="GET", body=None, user=None, headers=None):
    conn = http.client.HTTPSConnection(HOST,context=ssl.create_default_context(cafile=STATE/"ca.crt"),timeout=10)
    options = {"Content-Type":"application/json",**(headers or {})}
    if user:
        options["Authorization"]="Basic "+base64.b64encode(user.encode()).decode()
    try:
        conn.request(method,path,json.dumps(body) if body is not None else None,options)
        res = conn.getresponse()
        return res.status,res.headers,res.read()
    finally:
        conn.close()


def api(path,method="GET",body=None,allowed=(200,201)):
    password = json.loads(private(STATE/"harbor.json").read_bytes())["harborAdminPassword"]
    status,_,data = request("/api/v2.0/"+path,method,body,"admin:"+password)
    require(status in allowed,f"Harbor API returned {status}")
    return json.loads(data) if data else None


def check():
    status,_,html = request("/")
    require(status==200 and b"<html" in html.lower(),"Portal unavailable")
    require(api("health")["status"]=="healthy" and isinstance(api("projects"),list),"Unhealthy Harbor")
    status,h,_ = request("/v2/")
    require(status==401 and 'realm="https://'+HOST+'/service/token"' in h.get("WWW-Authenticate",""),
            "Unexpected registry challenge")
    require(request("/service/token?service=harbor-registry")[0]==200,"Token service unavailable")
    print("OK Harbor portal, projects, health, registry and token service")


def options():
    return ["harbor",str(artifact("harbor.tgz")),"-n","harbor","-f","KindOps/starter/harbor.yaml",
            "-f",str(values()),"--post-renderer",str(ROOT/"deploy/harbor/pin")]


if __name__ == "__main__":
    namespace("harbor")
    tls("harbor","harbor-local-tls","harbor.test")
    helm("upgrade","--install",*options(),"--wait","--timeout","9m")
    kube("-n","harbor","wait","pods","--all","--for=condition=Ready","--timeout=120s")
    check()
