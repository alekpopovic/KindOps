import platform
import shutil
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "KindOps/.local"
PORTS = {18443: ("argocd-server",443), 19090: ("tekton-dashboard",9097),
         18081: ("el-github",8080), 30443: None, 18080: None, 4040: None}


def output(*cmd):
    try:
        return subprocess.check_output(cmd, timeout=6, stderr=subprocess.DEVNULL,
                                       text=True).strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def owned(port):
    if port == 30443:
        fmt = '{{index .Config.Labels "io.x-k8s.kind.cluster"}}'
        return (STATE / "cluster.uid").is_file() and output(
            "docker","inspect","-f",fmt,"kindops-control-plane") == "kindops" and output(
            "docker","port","kindops-control-plane","30443/tcp") == "127.0.0.1:30443"
    import re
    info = output("ss","-Hltpn","sport", "=", str(port))
    if len(info.splitlines()) != 1 or f"127.0.0.1:{port} " not in info:
        return False
    match = re.search(r'pid=(\d+)',info)
    if not match:
        return False
    try:
        proc = Path("/proc") / match[1]
        args = (proc/"cmdline").read_text().split("\0")
        if port == 18080:
            return (proc/"cwd"/args[1]).resolve() == ROOT/"KindOps/starter/gateway.py"
        if port == 4040:
            return Path(args[0]).name == "ngrok" and "http://127.0.0.1:18080" in args and any(
                str(STATE/"ngrok.yml") in arg for arg in args)
        service, target = PORTS[port]
        return (Path(args[0]).name == "kubectl" and
                args[1:5] == ["--kubeconfig", str(STATE/"kubeconfig"), "--context", "kind-kindops"]
                and {"port-forward", "svc/"+service, f"{port}:{target}"} <= set(args))
    except (OSError, IndexError, UnicodeError):
        return False


def main():
    failed = False

    def check(ok, name, fix):
        nonlocal failed
        failed |= not ok
        print("OK" if ok else "FAIL", name, "" if ok else fix)

    arch = platform.machine()
    check(sys.platform == "linux" and arch in ("x86_64","aarch64"), sys.platform+" "+arch,
          "use Linux amd64 or arm64")
    check(sys.version_info >= (3,10), "python3", "install Python 3.10+")
    for cmd in "docker kind kubectl git helm openssl curl jq ngrok".split():
        check(bool(shutil.which(cmd)), cmd, f"install {cmd} and check PATH")
    for cmd in ("gh","tkn"):
        print("INFO", cmd, "available" if shutil.which(cmd) else "optional, missing")
    check(bool(output("docker","info","--format","{{.ServerVersion}}")), "Docker engine",
          "check local daemon and user access with docker info")
    for port in PORTS:
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1",port))
                print("OK",port,"free")
            except OSError:
                check(owned(port), f"{port} KindOps ownership",
                      f"collision, inspect ss -ltnp 'sport = :{port}'")
    try:
        addresses = {a[4][0] for a in socket.getaddrinfo("harbor.test",None)}
    except socket.gaierror:
        addresses = set()
    check(addresses == {"127.0.0.1"}, "harbor.test", "set 127.0.0.1 harbor.test in /etc/hosts")
    disk = shutil.disk_usage(ROOT).free / 2**30
    mem = next(int(l.split()[1]) for l in Path("/proc/meminfo").read_text().splitlines()
               if l.startswith("MemAvailable:")) / 2**20
    check(disk >= 15, f"disk {disk:.1f} GiB", "free at least 15 GiB")
    check(mem >= 4, f"memory {mem:.1f} GiB", "free at least 4 GiB")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
