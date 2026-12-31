import ipaddress
import json
import re
import socket
import subprocess
from config import STATE, guard, kube, private, require, save_once
from fetch import image


def core(text, ip):
    text = re.sub(r"(?ms)^    # KindOps begin\n.*?^    # KindOps end\n","",text)
    require(text.count(".:53 {")==1 and not re.search(r"(?m)^\s*hosts\b",text),
            "Review custom CoreDNS hosts configuration")
    block = f"""    # KindOps begin
    hosts /dev/null harbor.test {{
        {ip} harbor.test
        fallthrough
    }}
    # KindOps end
"""
    return text.replace(".:53 {\n",".:53 {\n"+block)


def trust():
    try:
        require(socket.gethostbyname("harbor.test")=="127.0.0.1","Fix host DNS first")
    except socket.gaierror:
        raise SystemExit("Fix host DNS first") from None
    node = "kindops-control-plane"
    ip = str(ipaddress.IPv4Address(kube("get","node",node,"-o",
        'jsonpath={.status.addresses[?(@.type=="InternalIP")].address}').decode()))
    guard()
    inspect = subprocess.check_output(["docker","inspect","-f",'{{(index .NetworkSettings.Networks "kind").IPAddress}}',node],text=True)
    require(inspect.strip()==ip,"Node address mismatch")
    subprocess.run(["docker","exec","-i",node,"sh","-ec",'''
        cat >/usr/local/share/ca-certificates/kindops.crt
        update-ca-certificates >/dev/null
        grep -v '# kindops$' /etc/hosts >/tmp/kindops.hosts
        echo "$1 harbor.test # kindops" >>/tmp/kindops.hosts
        cat /tmp/kindops.hosts >/etc/hosts
        test "$(getent hosts harbor.test | awk 'NR==1{print $1}')" = "$1"
    ''',"sh",ip],input=private(STATE/"ca.crt").read_bytes(),check=True)
    obj = json.loads(kube("-n","kube-system","get","cm","coredns","-ojson"))
    old = obj["data"]["Corefile"]
    save_once("Corefile.backup",old.encode())
    obj["data"]["Corefile"] = core(old,ip)
    if obj["data"]["Corefile"] != old:
        kube("-n","kube-system","replace","-f","-",data=json.dumps(obj).encode())
    result = kube("run","kindops-dns-probe","--rm","-i","--restart=Never","--image="+image("busybox"),
                  "--command","--","sh","-ec",'for i in $(seq 1 30); do nslookup harbor.test | grep -F "$1" && exit 0; sleep 3; done; exit 1',"sh",ip)
    require(ip.encode() in result,"Pod DNS unavailable")
    print("OK host, node and pod DNS",ip)


if __name__ == "__main__":
    trust()
