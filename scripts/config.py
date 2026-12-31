import json
import os
import re
import secrets
import stat
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "KindOps"
STATE = PACKAGE / ".local"
CONTEXT = "kind-kindops"
os.umask(0o077)


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def private(path, directory=False):
    try:
        info = path.lstat()
    except FileNotFoundError:
        raise SystemExit(f"Missing project state {path.name}, follow RUNBOOK.md") from None
    check = stat.S_ISDIR if directory else stat.S_ISREG
    require(check(info.st_mode) and info.st_uid == os.getuid() and
            stat.S_IMODE(info.st_mode) == (0o700 if directory else 0o600)
            and (directory or info.st_nlink == 1), f"Unsafe owner/type/mode on {path.name}")
    return path


def save_once(name, data):
    private(STATE, True)
    path = STATE / name
    try:
        with path.open("xb") as f:
            f.write(data)
    except FileExistsError:
        pass
    return private(path)


def init():
    STATE.mkdir(mode=0o700, exist_ok=True)
    private(STATE, True)
    for path in STATE.iterdir():
        private(path, path.is_dir())
    save_once("config.json", (PACKAGE/"config.example.json").read_bytes())
    key = save_once("webhook.secret", secrets.token_hex(32).encode())
    require(re.fullmatch(b"[0-9a-f]{64}",key.read_bytes()), "Invalid webhook.secret")
    print("OK Edit KindOps/.local/config.json before use")


def validate(c):
    require(isinstance(c,dict) and set(c) == {"source","branch","registry","image","domain","bot_id","bot_login"},
            "Expected one source, no gitops or extra keys")
    require(all(isinstance(v,str) for k,v in c.items() if k != "bot_id"),"Expected text")
    require(c["branch"] == "main" and c["registry"] == "harbor.test:30443" and
            c["image"] == "lab/demo", "Unexpected branch, registry or image")
    label = r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
    require(re.fullmatch(label+r"/[a-zA-Z0-9_.-]{1,100}", c["source"]) and
            c["source"].split("/")[1] not in {".",".."} and
            not c["source"].lower().startswith("owner/") and len(c["source"].split("/")[0]) <= 39,
            "Set GitHub OWNER/REPO")
    domain = c["domain"]
    require(1 < len(domain.split(".")) and len(domain) <= 253 and
            all(re.fullmatch(label,x) for x in domain.split(".")) and
            "your-domain" not in domain.lower(), "Set DNS domain")
    require(type(c["bot_id"]) is int and c["bot_id"] > 0 and
            re.fullmatch(label + r"\[bot\]", c["bot_login"]), "Set bot sender ID and login")
    return c


def config():
    private(STATE,True)
    return validate(json.loads(private(STATE/"config.json").read_bytes()))


def base(state=STATE):
    private(state,True)
    cfg = private(state/"kubeconfig")
    if state==PACKAGE/".local":
        from fetch import LOCK
        import hashlib
        tool=state/"bin/kubectl"
        require(not tool.is_symlink() and hashlib.sha256(tool.read_bytes()).hexdigest()==LOCK["files"]["kubectl"]["sha256"],"Verify kubectl with make fetch")
    cmd = [str(state/"bin/kubectl"),"--kubeconfig",str(cfg),"--context",CONTEXT]
    view = json.loads(subprocess.check_output(cmd+["config","view","-o","json"]))
    clusters = view.get("clusters",[])
    require(len(clusters)==1 and clusters[0].get("name")==CONTEXT and
            re.fullmatch(r"https://127[.]0[.]0[.]1:[0-9]+",clusters[0]["cluster"].get("server","")) and
            not clusters[0]["cluster"].get("insecure-skip-tls-verify") and
            not clusters[0]["cluster"].get("proxy-url") and
            not any("exec" in user["user"] or "auth-provider" in user["user"] for user in view.get("users",[])),
            "Unexpected local API server or authentication method")
    require(view.get("current-context") == CONTEXT and
            [c["name"] for c in view["contexts"]] == [CONTEXT], "Unexpected kubecontext")
    return cmd


def uid(cmd):
    result = subprocess.check_output(cmd+["--request-timeout=6s","get","ns","kube-system",
                                         "-o","jsonpath={.metadata.uid}"],text=True)
    require(re.fullmatch("[0-9a-f-]{36}",result),"Invalid cluster UID")
    return result


def guard(state=STATE):
    cmd = base(state)
    saved = private(state/"cluster.uid").read_text().strip()
    require(uid(cmd) == saved, "Cluster UID mismatch")
    return cmd


def kube(*args, data=None, timeout=180, sensitive=False):
    return subprocess.run(guard()+list(args),input=data,stdout=subprocess.PIPE,
                          check=True,timeout=timeout,stderr=subprocess.DEVNULL if sensitive else None).stdout


def helm(*args):
    cmd = guard()
    return subprocess.check_output(["helm","--kubeconfig",cmd[2],"--kube-context",CONTEXT,*args],
                                   timeout=650)


if __name__ == "__main__":
    init()
