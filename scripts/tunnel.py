import http.client
import json
import os
import signal
import subprocess
import sys
import time
from config import STATE, config, private, require, save_once
from doctor import owned

UPSTREAM="http://127.0.0.1:18080"
SETTINGS=b'version: "3"\nagent:\n  web_addr: 127.0.0.1:4040\n'


def validate(items,url):
    require(len(items)==1 and items[0]["public_url"]==url and
            items[0]["config"]["addr"]==UPSTREAM,"Unexpected tunnel mapping")


def start(url):
    require(owned(18080) and owned(18081),"Start the project relay first")
    path=save_once("ngrok.yml",SETTINGS)
    require(path.read_bytes()==SETTINGS,"Review ngrok config")
    inspect=os.environ.get("INSPECT","0")
    require(inspect in ("0","1"),"Expected INSPECT=0 or 1")
    env=dict(os.environ,NGROK_AUTHTOKEN=private(STATE/"ngrok.token").read_text().strip())
    def stop(*args):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,stop)
    child=subprocess.Popen(["ngrok","http",UPSTREAM,"--config",str(path),"--url",url,
                            "--inspect="+str(inspect=="1").lower()],env=env,
                           stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            require(child.poll() is None,"ngrok stopped, check token and assigned domain")
            time.sleep(.5)
            try:
                conn=http.client.HTTPConnection("127.0.0.1",4040,timeout=2)
                conn.request("GET","/api/tunnels")
                items=json.loads(conn.getresponse().read())["tunnels"]
                conn.close()
            except OSError:
                continue
            if items:
                validate(items,url)
                require(owned(4040),"Unexpected agent listener")
                print("OK",url+"/github",flush=True)
                break
        else:
            raise SystemExit("ngrok timeout")
        while child.poll() is None:
            require(owned(18080) and owned(18081),"Relay stopped")
            time.sleep(2)
        raise SystemExit("Tunnel closed")
    except KeyboardInterrupt:
        pass
    finally:
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__=="__main__":
    url="https://"+config()["domain"]
    if sys.argv[1]=="url":
        print(url+"/github")
    else:
        start(url)
