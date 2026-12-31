import http.client
import threading
import unittest
from unittest.mock import patch
from starter import gateway as g


class HTTP(unittest.TestCase):
    def test_signed_http(self):
        body=g.json.dumps(dict(repository={"full_name":"org/demo"},ref="refs/heads/main",
                               deleted=False,before="a"*40,after="b"*40)).encode()
        sig="sha256="+g.hmac.digest(b"key",body,"sha256").hex()
        db=g.sqlite3.connect(":memory:",check_same_thread=False)
        self.addCleanup(db.close)
        original=g.deliver
        sent=[]
        def deliver(*args):
            return original(*args,send=lambda data,h:sent.append(data) or True,policy=lambda c,d:"build-source")
        with patch.multiple(g,create=True,cfg=dict(source="org/demo",branch="main"),key=b"key",db=db,deliver=deliver):
            for attempt in range(2):
                with g.HTTPServer(("127.0.0.1",0),g.Handler) as server:
                    def post(path="/github",length=len(body),duplicate=False):
                        worker=threading.Thread(target=server.handle_request,daemon=True)
                        worker.start()
                        conn=http.client.HTTPConnection(*server.server_address,timeout=2)
                        conn.putrequest("POST",path)
                        for k,v in [("Content-Type","application/json"),("X-GitHub-Event","push"),
                                    ("Content-Length",str(length)),("X-Hub-Signature-256",sig)]:
                            conn.putheader(k,v)
                        if duplicate:
                            conn.putheader("X-GitHub-Event","push")
                        conn.endheaders(body)
                        status=conn.getresponse().status
                        conn.close()
                        worker.join(2)
                        return status
                    self.assertEqual(post("/wrong"),404)
                    self.assertEqual(post(length=g.LIMIT+1),413)
                    self.assertEqual(post(duplicate=True),400)
                    self.assertEqual(post(),204 if attempt else 202)
        self.assertEqual(sent,[body])

    def test_tunnel_mapping(self):
        import sys
        from pathlib import Path
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
        from tunnel import validate,UPSTREAM
        item={"public_url":"https://lab.example","config":{"addr":UPSTREAM}}
        validate([item],item["public_url"])
        with self.assertRaises(SystemExit):
            validate([item,item],item["public_url"])
        item["config"]["addr"]="http://127.0.0.1:19090"
        with self.assertRaises(SystemExit):
            validate([item],item["public_url"])
