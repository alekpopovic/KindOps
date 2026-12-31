"""Run from anywhere. No persistent background services."""
import argparse,json,signal,socket,subprocess,time,webbrowser
from pathlib import Path
STATE=Path(__file__).resolve().parent/'.local'
FORWARDS=[('argocd','argocd-server',18443,443),('tekton-pipelines','tekton-dashboard',19090,9097)]
URLS={18443:'https://127.0.0.1:18443',19090:'http://127.0.0.1:19090',
      30443:'https://harbor.test:30443',4040:'http://127.0.0.1:4040'}
def listening(port):
    try:
        with socket.create_connection(('127.0.0.1',port),timeout=.4):
            return True
    except OSError:
        return False
def report():
    for port,url in URLS.items():
        print('TCP OK' if listening(port) else 'OFF   ',url,flush=True)
def command():
    cfg=STATE/'kubeconfig'
    if not cfg.is_file():
        raise SystemExit('Missing KindOps/.local/kubeconfig')
    base=['kubectl','--kubeconfig',str(cfg),'--context','kind-kindops']
    uid=(STATE/'cluster.uid').read_text().strip() if (STATE/'cluster.uid').exists() else ''
    if not uid:
        raise SystemExit('Missing KindOps/.local/cluster.uid')
    actual=subprocess.check_output(base+['--request-timeout=6s','get','ns','kube-system','-o','jsonpath={.metadata.uid}'],text=True)
    if actual!=uid:
        raise SystemExit('Cluster UID mismatch')
    return base
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--status',action='store_true')
    parser.add_argument('--open',action='store_true')
    args=parser.parse_args()
    if args.status:
        report()
        return
    base=command()
    children=[]
    def stop(*args):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,stop)
    try:
        for ns,svc,port,target in FORWARDS:
            if listening(port):
                raise SystemExit(f'Port {port} busy')
            children.append(subprocess.Popen(base+['-n',ns,'port-forward','--address=127.0.0.1','svc/'+svc,f'{port}:{target}']))
        for _ in range(80):
            if any(p.poll() is not None for p in children):
                raise SystemExit('Port-forward failed')
            if all(listening(p) for _,_,p,_ in FORWARDS):
                break
            time.sleep(.25)
        else:
            raise SystemExit('Port-forward timeout')
        report()
        if socket.gethostbyname('harbor.test')!='127.0.0.1':
            raise SystemExit('Expected 127.0.0.1 harbor.test in /etc/hosts')
        if args.open:
            for port,url in URLS.items():
                if listening(port):
                    webbrowser.open_new_tab(url)
        while all(p.poll() is None for p in children):
            time.sleep(1)
        raise SystemExit('Forward stopped. Restart dashboards.py')
    except KeyboardInterrupt:
        pass
    except socket.gaierror:
        raise SystemExit('Add 127.0.0.1 harbor.test to /etc/hosts')
    finally:
        for p in children:
            if p.poll() is None:
                p.terminate()
            try:
                p.wait(timeout=4)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
if __name__=='__main__':
    main()
