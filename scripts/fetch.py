import hashlib
import json
import platform
import subprocess
import tarfile
import tempfile
from pathlib import Path
from config import ROOT, STATE, private, require

LOCK = json.loads((ROOT/"versions.lock.json").read_bytes())
CACHE = STATE/"cache"


def checked(path, digest):
    require(hashlib.sha256(private(path).read_bytes()).hexdigest() == digest,
            f"Checksum mismatch, quarantine {path.name} before retry")
    return path


def artifact(name):
    return checked(CACHE/name,LOCK["files"][name]["sha256"])


def image(prefix):
    matches = [name+"@"+digest for name,digest in LOCK["images"].items() if prefix in name]
    require(len(matches)==1, "Ambiguous image "+prefix)
    return matches[0]


def pinned(text):
    import re
    for name,digest in LOCK["images"].items():
        text = re.sub(re.escape(name)+r'(?![@\w.-])',name+"@"+digest,text)
    return text


def install(name,data):
    target = STATE/"bin"/name
    if target.exists():
        require(not target.is_symlink() and target.read_bytes()==data, "Unexpected "+name)
    else:
        with target.open("xb") as f:
            f.write(data)
        target.chmod(0o700)


def fetch():
    private(STATE,True)
    require(platform.system()=="Linux" and platform.machine()=="x86_64", "Lock requires linux/amd64")
    version = subprocess.check_output(["helm","--kubeconfig",str(STATE/"kubeconfig"),
        "--kube-context","kind-kindops","version","--short"],text=True).strip().split("+")[0]
    require(version==LOCK["helm"],"Use locked Helm "+LOCK["helm"])
    for path in (CACHE,STATE/"bin"):
        path.mkdir(exist_ok=True)
        private(path,True)
    for name,entry in LOCK["files"].items():
        if not (CACHE/name).exists():
            with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
                target = Path(tmp)/name
                subprocess.run(["curl","-q","--proto","=https","--proto-redir","=https",
                                "-fsSL","--max-time","150",entry["url"],"-o",target],check=True)
                checked(target,entry["sha256"]).rename(CACHE/name)
        artifact(name)
        print("OK",name)
    install("kubectl",artifact("kubectl").read_bytes())
    with tarfile.open(artifact("kustomize.tgz")) as tar:
        install("kustomize",tar.extractfile("kustomize").read())
    chart = subprocess.check_output(["helm","--kubeconfig",str(STATE/"kubeconfig"),
        "--kube-context","kind-kindops","template","harbor",str(artifact("harbor.tgz")),
        "-f","KindOps/starter/harbor.yaml"],text=True)
    for key in ("nodePort: 30443","harbor-local-tls","https://harbor.test:30443"):
        require(key in chart,"Missing chart setting "+key)
    require("--read-only=true" in artifact("dashboard.yaml").read_text(),"Unsafe dashboard")
    print("OK Harbor NodePort/TLS and Dashboard mode")


if __name__ == "__main__":
    fetch()
