import base64
import hashlib
import http.client
import io
import json
import os
import subprocess
import tarfile
import tempfile
import time
import urllib.request
from pathlib import Path
from publish import publish


def encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=")


def api(path,token,body=None):
    conn = http.client.HTTPSConnection("api.github.com",timeout=15)
    try:
        conn.request("POST" if body else "GET","/"+path,json.dumps(body) if body else None,
                     {"User-Agent":"KindOps","Authorization":"Bearer "+token,
                      "Content-Type":"application/json","Accept":"application/vnd.github+json"})
        response=conn.getresponse()
        if response.status not in (200,201):
            raise SystemExit("GitHub App access denied")
        return json.loads(response.read())
    finally:
        conn.close()


def issue(c):
    now=int(time.time())
    app=int(Path("/app/id").read_text())
    unsigned=encode(b'{"alg":"RS256","typ":"JWT"}')+b"."+encode(json.dumps(
        dict(iss=app,iat=now-60,exp=now+480)).encode())
    signature=subprocess.check_output(["openssl","dgst","-sha256","-sign","/app/key"],input=unsigned)
    jwt=(unsigned+b"."+encode(signature)).decode()
    login=c["bot_login"]
    source=c["source"]
    if api("app",jwt)["slug"]+"[bot]"!=login:
        raise SystemExit("Unexpected App identity")
    install=api("repos/"+source+"/installation",jwt)
    if install["repository_selection"]!="selected" or install["permissions"].get("contents")!="write":
        raise SystemExit("Review installation scope")
    token=api("app/installations/"+str(install["id"])+"/access_tokens",jwt,
              {"permissions":{"contents":"write"}})["token"]
    if api("users/"+login,token)["id"]!=c["bot_id"]:
        raise SystemExit("Unexpected sender ID")
    repos=api("installation/repositories",token)
    if repos["total_count"]!=1 or repos["repositories"][0]["full_name"]!=source:
        raise SystemExit("Install App only on configured repository")
    return token


if __name__=="__main__":
    c=json.loads(Path("/trusted/settings.json").read_bytes())
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as tmp:
        entry=c["kustomize"]
        with urllib.request.urlopen(entry["url"],timeout=45) as res:
            data=res.read()
        if hashlib.sha256(data).hexdigest()!=entry["sha256"]:
            raise SystemExit("Kustomize checksum mismatch")
        tool=Path(tmp)/"kustomize"
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            tool.write_bytes(tar.extractfile("kustomize").read())
        tool.chmod(0o700)
        helper=Path(tmp)/"askpass"
        helper.write_text('#!/bin/sh\ncase "$1" in *Username*) echo x-access-token;; *) cat "$(dirname "$0")/token";; esac\n')
        helper.chmod(0o700)
        (Path(tmp)/"token").write_text(issue(c))
        result=publish("https://github.com/"+c["source"]+".git",os.environ["REVISION"],
                       os.environ["DIGEST"],tool,c["bot_login"],helper)
        Path(os.environ["RESULT"]).write_text(result)
