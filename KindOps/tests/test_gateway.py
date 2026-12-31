import unittest
from starter.gateway import deliver, sqlite3, json, hmac
class Relay(unittest.TestCase):
    def setUp(self):
        self.cfg=dict(source='org/demo',branch='main')
        self.db=sqlite3.connect(':memory:')
        self.sent=[]
        self.policy=lambda cfg,data:'build-source'
        self.data=dict(repository=dict(full_name='org/demo'),ref='refs/heads/main',deleted=False,before='0'*40,after='a'*40)
    def post(self,event='push',bad=False,ok=True):
        body=json.dumps(self.data).encode()
        sig='sha256='+hmac.digest(b'test',body,'sha256').hex()
        headers={'X-GitHub-Event':event,'X-Hub-Signature-256':'bad' if bad else sig}
        return deliver(self.cfg,b'test',self.db,headers,body,lambda b,h:self.sent.append(b) or ok,self.policy)
    def test_accept(self):
        self.assertEqual(self.post(),202)
        self.assertEqual(self.post(),204)
        self.assertEqual(self.sent,[json.dumps(self.data).encode()])
    def test_retry(self):
        self.assertEqual(self.post(ok=False),502)
        self.assertEqual(self.post(),202)
    def test_signature(self):
        self.assertEqual(self.post(bad=True),403)
    def test_filters(self):
        self.assertEqual(self.post('pull_request'),204)
        self.data['ref']='refs/heads/dev'
        self.assertEqual(self.post(),204)
        self.data['repository']['full_name']='org/other'
        self.assertEqual(self.post(),403)
        self.assertFalse(self.sent)
    def test_delete(self):
        self.data['deleted']=True
        self.assertEqual(self.post(),204)
    def test_ping(self):
        self.data['zen']='hello'
        self.assertEqual(self.post('ping'),200)
        self.assertFalse(self.sent)
    def test_sha(self):
        self.data['after']='xyz'
        self.assertEqual(self.post(),400)

    def test_never_forward_skipped(self):
        for reason in ['skip-bot-promotion','skip-no-build-inputs']:
            self.policy=lambda cfg,data:reason
            self.assertEqual(self.post(),204)
        self.assertFalse(self.sent)
    def test_unavailable(self):
        def broken(*args): raise OSError()
        self.policy=broken
        self.assertEqual(self.post(),503)
        self.assertFalse(self.sent)

    def test_timeout(self):
        def timeout(*args):
            raise TimeoutError
        self.policy=timeout
        self.assertEqual(self.post(),503)
        self.assertFalse(self.sent)
