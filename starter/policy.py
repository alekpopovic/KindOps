"""Decide before forwarding a signed event. Use a dedicated full bare mirror."""
import os, re, subprocess
from pathlib import Path

ZERO='0'*40
MANIFEST='kubernetes/overlays/local/kustomization.yaml'
EXCLUDED=(b'kubernetes/',b'argocd/',b'tekton/',b'docs/',b'KindOps/')
def build_input(path):
    return path != b'README.md' and not path.startswith(EXCLUDED)

def git(repo,*args):
    env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_NO_REPLACE_OBJECTS='1')
    return subprocess.run(['git','--git-dir='+str(repo),*args],env=env,
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=6).stdout

def changed(repo,base,tip):
    return [p for p in git(repo,'diff','--no-ext-diff','--no-textconv',
        '--no-renames','--name-only','-z',base,tip,'--').split(b'\0') if p]

def decide(cfg,data,repo):
    name=cfg['source']
    if not re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+',name) or cfg['branch']!='main':
        raise ValueError('invalid source')
    before,after=data['before'],data['after']
    if not all(isinstance(s,str) and re.fullmatch('[0-9a-f]{40}',s) for s in (before,after)) or after==ZERO:
        raise ValueError('invalid range')
    url='https://github.com/'+name+'.git'
    if git(repo,'remote','get-url','origin').decode().strip()!=url:
        raise ValueError('unexpected origin')
    if git(repo,'rev-parse','--is-shallow-repository').strip()!=b'false':
        raise ValueError('full history required')
    git(repo,'fetch','--no-tags','origin','+refs/heads/main:refs/remotes/origin/main')
    git(repo,'merge-base','--is-ancestor',after,'refs/remotes/origin/main')
    if before==ZERO:
        return 'build-initial'
    paths=changed(repo,before,after)
    if any(map(build_input,paths)):
        return 'build-source'
    sender=data.get('sender') or {}
    trusted=(type(cfg.get('bot_id')) is int and cfg['bot_id']>0 and
             sender.get('id')==cfg['bot_id'] and sender.get('login')==cfg['bot_login'])
    if trusted and paths==[MANIFEST.encode()]:
        message=git(repo,'log','-1','--format=%s',after).strip()
        if re.fullmatch(rb'chore\(deploy\): update image to [0-9a-f]{40} \[skip ci\]',message):
            return 'skip-bot-promotion'
    return 'skip-no-build-inputs'

def classify(cfg,data):
    return decide(cfg,data,Path(__file__).resolve().parents[1]/'.local'/'source.git')
