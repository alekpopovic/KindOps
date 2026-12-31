import http.client
import json
import re
import ssl
import sys
from pathlib import Path

HOST = "harbor.test:30443"


def validated(value):
    if not isinstance(value,str) or not re.fullmatch("sha256:[0-9a-f]{64}",value):
        raise ValueError("Invalid image digest")
    return value


def verify(revision,digest,auth,ca):
    validated(digest)
    if not re.fullmatch("[0-9a-f]{40}",revision):
        raise ValueError("Invalid revision")
    conn = http.client.HTTPSConnection(HOST,context=ssl.create_default_context(cafile=ca),timeout=10)
    conn.request("GET","/service/token?service=harbor-registry&scope=repository:lab/demo:pull",
                 headers={"Authorization":"Basic "+auth})
    result = conn.getresponse()
    if result.status!=200:
        raise SystemExit("Harbor authentication failed")
    token = json.loads(result.read())["token"]
    conn.request("HEAD","/v2/lab/demo/manifests/"+revision,headers={
        "Authorization":"Bearer "+token,
        "Accept":"application/vnd.oci.image.index.v1+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json, application/vnd.docker.distribution.manifest.list.v2+json"})
    response = conn.getresponse()
    if response.status!=200 or response.getheader("Docker-Content-Digest")!=digest:
        raise SystemExit("Harbor manifest digest mismatch")
    conn.close()


if __name__=="__main__":
    auth = json.loads(Path("/auth/config.json").read_bytes())["auths"][HOST]["auth"]
    digest = json.loads(Path("/metadata/build.json").read_bytes())["containerimage.digest"]
    verify(sys.argv[1],digest,auth,"/ca/ca.crt")
    Path(sys.argv[2]).write_text(digest)
