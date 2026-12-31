"""Local GitHub to Tekton relay. Python 3.10+, stdlib only."""
import subprocess
if __package__:
    from .policy import classify
else:
    from policy import classify
import hashlib, hmac, http.client, json, re, sqlite3, time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / '.local'
LIMIT = 2 * 1024 * 1024

def forward(body, headers):
    conn = http.client.HTTPConnection('127.0.0.1', 18081, timeout=5)
    try:
        conn.request('POST','/',body,headers)
        return 200 <= conn.getresponse().status < 300
    finally:
        conn.close()

def deliver(cfg, key, db, headers, body, send=forward, policy=classify):
    sig = 'sha256=' + hmac.new(key,body,hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig.encode(),headers.get('X-Hub-Signature-256','').encode()):
        return 403
    try:
        event = headers.get('X-GitHub-Event')
        data = json.loads(body)
        repo = data['repository']['full_name']
        if repo != cfg['source']:
            return 403
        if event == 'ping' and 'zen' in data:
            return 200
        if cfg['branch'] != 'main':
            return 403
        if (event != 'push' or data.get('ref') != 'refs/heads/'+cfg['branch']
            or data.get('deleted') is not False):
            return 204
        sha = data['after']
        if not isinstance(sha,str) or not re.fullmatch('[0-9a-f]{40}',sha) or sha == '0'*40:
            return 400
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
        return 400
    token = hashlib.sha256(body).hexdigest()
    db.execute('CREATE TABLE IF NOT EXISTS accepted (id TEXT PRIMARY KEY, ts INTEGER)')
    if db.execute('SELECT 1 FROM accepted WHERE id=?',(token,)).fetchone():
        return 204
    try:
        reason=policy(cfg,data)
    except (subprocess.SubprocessError,OSError,ValueError,KeyError,TypeError,AttributeError):
        print('policy unavailable',sha,flush=True)
        return 503
    print(reason,sha,flush=True)
    if reason in ('skip-no-build-inputs','skip-bot-promotion'):
        return 204
    if reason not in ('build-source','build-initial'):
        return 503
    out = {'Content-Type':'application/json','X-GitHub-Event':'push',
           'X-Hub-Signature-256':sig,'X-GitHub-Delivery':token[:32]}
    try:
        if not send(body,out):
            return 502
    except (OSError,http.client.HTTPException):
        return 502
    with db:
        db.execute('INSERT INTO accepted VALUES (?,?)',(token,int(time.time())))
    return 202

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass
    def setup(self):
        super().setup()
        self.connection.settimeout(7)
    def do_POST(self):
        if self.path != '/github':
            return self.send_error(404)
        if self.headers.get_content_type() != 'application/json':
            return self.send_error(415)
        for name in ('X-Hub-Signature-256','X-GitHub-Event','Content-Length'):
            if len(self.headers.get_all(name,[])) != 1:
                return self.send_error(400)
        size = self.headers['Content-Length']
        if 'Transfer-Encoding' in self.headers or not re.fullmatch('[0-9]{1,8}',size):
            return self.send_error(400)
        if int(size)>LIMIT:
            return self.send_error(413)
        body=self.rfile.read(int(size))
        if len(body)!=int(size):
            return self.send_error(400)
        self.send_response(deliver(cfg,key,db,self.headers,body))
        self.end_headers()

if __name__ == '__main__':
    cfg=json.loads((STATE/'config.json').read_text())
    path=STATE/'webhook.secret'
    key=path.read_bytes().strip()
    if len(key)<32 or path.stat().st_mode & 0o077 or 'OWNER/' in cfg['source']:
        raise SystemExit('Check repository and webhook.secret (32+ bytes, chmod 600)')
    db=sqlite3.connect(STATE/'relay.db')
    HTTPServer(('127.0.0.1',18080),Handler).serve_forever()
