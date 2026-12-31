import json
import os
import signal
import sqlite3
import subprocess
import sys
import time
from pathlib import Path
from config import ROOT, PACKAGE, STATE, guard, private, require, kube

SERVICES={"ui":PACKAGE/"dashboards.py","relay":ROOT/"scripts/relay.py","tunnel":ROOT/"scripts/tunnel.py"}


def owners():
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            if proc.stat().st_uid!=os.getuid():
                continue
            args=(proc/"cmdline").read_bytes().split(b"\0")
            if len(args)<3 or not Path(os.fsdecode(args[0])).name.startswith("python"):
                continue
            path=(proc/"cwd"/os.fsdecode(args[1])).resolve()
            for name,script in SERVICES.items():
                if path==script and (name!="tunnel" or args[2]==b"start") and args[2]!=b"reset":
                    yield name,int(proc.name)
        except (OSError,ValueError):
            continue


def down():
    for name in ("tunnel","relay","ui"):
        for service,pid in list(owners()):
            if name!=service:
                continue
            handle=os.pidfd_open(pid)
            try:
                if (name,pid) in owners():
                    signal.pidfd_send_signal(handle,signal.SIGTERM)
            finally:
                os.close(handle)
        for _ in range(60):
            if name not in dict(owners()):
                break
            time.sleep(.2)
        else:
            raise SystemExit("Stop "+name+" manually")
    print("Owned forwards stopped. Cluster and volumes retained.")


def status():
    print("Running",list(owners()))
    repo=STATE/"source.git"
    if repo.exists():
        sys.path.insert(0,str(PACKAGE))
        from starter.policy import git
        print("Mirror main",git(repo,"rev-parse","--verify","refs/remotes/origin/main").decode().strip())
        git(repo,"fsck","--connectivity-only")
    else:
        print("Mirror uninitialized")
    if (STATE/"relay.db").exists():
        with sqlite3.connect(private(STATE/"relay.db").as_uri()+"?mode=ro",uri=True) as db:
            if db.execute("select name from sqlite_master where name='audit'").fetchone():
                print("Last classification",db.execute("select ts,reason,revision from audit order by rowid desc limit 1").fetchone())
    if (STATE/"cluster.uid").exists():
        print(kube("get","nodes","-oname").decode())
        print(kube("-n","ci","get","pipelineruns","-oname").decode())
    else:
        print("Cluster uninitialized")


def destroy():
    print("WARNING This permanently removes local cluster data including Harbor PVCs.",flush=True)
    require(os.environ.get("CONFIRM")=="delete-kindops-data","Set CONFIRM=delete-kindops-data after backup")
    guard()
    down()
    cmd=guard()
    subprocess.run(["kind","delete","cluster","--name","kindops","--kubeconfig",cmd[2]],
                   env=dict(os.environ,KUBECONFIG=cmd[2]),check=True,timeout=180)
    for name in ("cluster.uid","kubeconfig"):
        (STATE/name).unlink(missing_ok=True)


if __name__=="__main__":
    {"status":status,"down":down,"destroy":destroy}[sys.argv[1]]()
