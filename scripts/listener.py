import re
from config import ROOT, STATE, config, private, require, kube
from resources import apply, secret, service

source=config()["source"]
key=private(STATE/"webhook.secret").read_bytes()
require(re.fullmatch(b"[a-f0-9]{64}",key),"Invalid webhook key")
secret("ci","github-hook",{"token":key})
for name in ("binding","template","listener"):
    text=(ROOT/"tekton/triggers"/(name+".yaml")).read_text()
    apply(text.replace("alekpopovic/KindOps",source).encode())
kube("-n","ci","wait","eventlistener/github","--for=condition=Ready","--timeout=120s")
service("ci","el-github",8080)
print("OK private signed push listener")
