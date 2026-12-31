import base64
import http.client
import json
import ssl
import sys
from config import STATE, kube, require
from controllers import dashboard, install
from resources import namespace, tls, service
import harbor


def check():
    dashboard()
    service("argocd","argocd-server",443)
    harbor.check()
    for port in (18443,19090,4040):
        if port==18443:
            conn = http.client.HTTPSConnection("127.0.0.1",port,timeout=6,
                                                context=ssl.create_default_context(cafile=STATE/"ca.crt"))
        else:
            conn = http.client.HTTPConnection("127.0.0.1",port,timeout=6)
        try:
            conn.request("GET","/api/tunnels" if port==4040 else "/")
            response = conn.getresponse()
            body = response.read()
            require(response.status==200 and ("tunnels" in json.loads(body) if port==4040
                    else b"<html" in body.lower()),f"Invalid UI {port}")
            print("OK",port)
        except ConnectionRefusedError:
            if port!=4040:
                raise
            print("OFF ngrok")
        finally:
            conn.close()


def login():
    require(sys.stdout.isatty() and sys.stdin.isatty(),"Use a private interactive terminal")
    password = kube("-n","argocd","get","secret","argocd-initial-admin-secret","-ojsonpath={.data.password}")
    with open("/dev/tty","w") as tty:
        tty.write("admin (rotate immediately) "+base64.b64decode(password).decode()+"\n")


if __name__ == "__main__":
    if sys.argv[1]=="install":
        namespace("argocd")
        tls("argocd","argocd-server-tls","localhost")
        install("argocd","argocd")
        service("argocd","argocd-server",443)
        kube("-n","argocd","exec","deploy/argocd-repo-server","--","getent","hosts","github.com")
        print("OK Argo CD")
    elif sys.argv[1]=="login":
        login()
    else:
        check()
