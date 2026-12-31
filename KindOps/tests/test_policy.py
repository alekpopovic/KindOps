import unittest,subprocess,tempfile,os
from pathlib import Path
from unittest.mock import patch
from starter.policy import decide,MANIFEST,ZERO
from starter.gateway import deliver,json,hmac,sqlite3

class GitGuard(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.work=self.root/'work'
        self.work.mkdir()
        self.bare=self.root/'cache.git'
        self.cfg=dict(source='org/demo',bot_login='ci[bot]',bot_id=42,branch='main')
        self.sender=dict(id=42,login='ci[bot]')
        self.run_git('init','-b','main')
        self.run_git('config','user.name','Local')
        self.run_git('config','user.email','test@example.org')
        self.a=self.commit('src/a','initial')
        self.run_git('init','--bare',str(self.bare))
        self.run_git('--git-dir='+str(self.bare),'remote','add','origin','https://github.com/org/demo.git')
        # Intercept only transport so origin validation still exercises the production code.
        from starter import policy
        original=policy.git
        def local(repo,*args):
            if args[0]=='fetch':
                args=('fetch','--no-tags',str(self.work),args[-1])
            return original(repo,*args)
        mock=patch.object(policy,'git',local)
        mock.start()
        self.addCleanup(mock.stop)
        self.msg='chore(deploy): update image to '+self.a+' [skip ci]'
    def run_git(self,*args):
        return subprocess.check_output(['git',*args],cwd=self.work,stderr=subprocess.PIPE).decode().strip()
    def commit(self,path,msg):
        f=self.work/path
        f.parent.mkdir(exist_ok=True,parents=True)
        f.write_text(msg)
        self.run_git('add','-A')
        self.run_git('commit','-m',msg)
        return self.run_git('rev-parse','HEAD')
    def decision(self,b,a):
        return decide(self.cfg,dict(before=b,after=a,sender=self.sender),self.bare)
    def test_initial(self):
        self.assertEqual(self.decision(ZERO,self.a),'build-initial')
    def test_bot(self):
        b=self.commit(MANIFEST,self.msg)
        self.assertEqual(self.decision(self.a,b),'skip-bot-promotion')
        self.sender['id']=1
        self.assertEqual(self.decision(self.a,b),'skip-no-build-inputs')
    def test_docs(self):
        self.assertEqual(self.decision(self.a,self.commit('README.md','docs')),'skip-no-build-inputs')
    def test_mixed(self):
        self.commit('src/b','change')
        self.assertEqual(self.decision(self.a,self.commit(MANIFEST,self.msg)),'build-source')
    def test_marker(self):
        self.assertEqual(self.decision(self.a,self.commit('Dockerfile',self.msg)),'build-source')
    def test_rename_out(self):
        self.run_git('mv','src/a','README.md')
        self.assertEqual(self.decision(self.a,self.commit('docs/a','rename')),'build-source')
    def test_removed(self):
        (self.work/'src/a').unlink()
        self.assertEqual(self.decision(self.a,self.commit(MANIFEST,self.msg)),'build-source')
    def test_unknown_path(self):
        self.assertEqual(self.decision(self.a,self.commit('strange\nfile','new')),'build-source')
    def test_round_trip(self):
        db=sqlite3.connect(':memory:')
        sent=[]
        def post(b,a):
            body=json.dumps(dict(before=b,after=a,sender=self.sender,ref='refs/heads/main',
                deleted=False,repository={'full_name':'org/demo'})).encode()
            headers={'X-GitHub-Event':'push','X-Hub-Signature-256':'sha256='+hmac.digest(b'k',body,'sha256').hex()}
            return deliver(self.cfg,b'k',db,headers,body,lambda b,h:sent.append(b) or True,
                lambda c,d:decide(c,d,self.bare))
        b=self.commit('src/a','feature')
        self.assertEqual(post(self.a,b),202)
        c=self.commit(MANIFEST,'chore(deploy): update image to '+b+' [skip ci]')
        self.assertEqual(post(b,c),204)
        self.assertEqual(post(self.a,b),204)
        self.assertEqual(post('f'*40,c),503)
        self.assertEqual(len(sent),1)

    def test_rollback_skips(self):
        b=self.commit(MANIFEST,self.msg)
        self.run_git("revert","--no-edit",b)
        self.assertEqual(self.decision(b,self.run_git("rev-parse","HEAD")),"skip-no-build-inputs")
