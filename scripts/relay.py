import os
import re
import signal
import socket
import sqlite3
import subprocess
import sys
import time
from config import ROOT, PACKAGE, STATE, config, private, guard, require, kube
from resources import service
sys.path.insert(0,str(PACKAGE))
from starter.policy import git


def reset(sha):
    require(re.fullmatch("[a-f0-9]{40}",sha),"Invalid SHA")
    require(not kube("-n","ci","get","pipelinerun","push-"+sha,"--ignore-not-found","-oname").strip(),
            "Inspect existing run and history before retry")
    with sqlite3.connect(private(STATE/"relay.db")) as db:
        count=db.execute("delete from accepted where revision=?",(sha,)).rowcount
        print("Cleared",count,"entries after run absence check")


def start():
    c=config()
    repo=STATE/"source.git"
    url="https://github.com/"+c["source"]+".git"
    if not repo.exists():
        subprocess.run(["git","init","--bare","-q",repo],check=True)
        git(repo,"remote","add","origin",url)
    private(repo,True)
    require(git(repo,"remote","get-url","origin").decode().strip()==url,"Unexpected mirror origin")
    require(git(repo,"rev-parse","--is-bare-repository").strip()==b"true","Expected bare mirror")
    if (STATE/"relay.token").exists():
        private(STATE/"relay.token")
    git(repo,"fetch","--no-tags","origin","+refs/heads/main:refs/remotes/origin/main")
    service("ci","el-github",8080)
    cmd=guard()+["-n","ci","port-forward","--address=127.0.0.1","svc/el-github","18081:8080"]
    children=[]
    def stop(*args):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,stop)
    try:
        for port,command in [(18081,cmd),(18080,[sys.executable,str(PACKAGE/"starter/gateway.py")])]:
            with socket.socket() as probe:
                probe.bind(("127.0.0.1",port))
            child=subprocess.Popen(command)
            children.append(child)
            for _ in range(60):
                require(child.poll() is None,"Relay component failed")
                try:
                    with socket.create_connection(("127.0.0.1",port),timeout=.2):
                        break
                except OSError:
                    time.sleep(.2)
            else:
                raise SystemExit("Relay readiness timeout")
        print("OK loopback relay",flush=True)
        while all(p.poll() is None for p in children):
            time.sleep(.5)
        raise SystemExit("Relay interrupted. Inspect Recent Deliveries")
    except KeyboardInterrupt:
        pass
    finally:
        for p in reversed(children):
            if p.poll() is None:
                p.terminate()
            try:
                p.wait(4)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()


if __name__=="__main__":
    if len(sys.argv)>1:
        reset(os.environ.get("REVISION",""))
    else:
        start()
