import os
import re
import subprocess
import tempfile
from pathlib import Path
from digest import validated
from overlay import FILE, IMAGE, OVERLAY, pair, render
from policy import build_input, changed


def publish(url,revision,digest,tool,login,helper=None,push=None):
    validated(digest)
    if not re.fullmatch("[0-9a-f]{40}",revision):
        raise ValueError("Bad revision")
    for attempt in range(3):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            env = dict(PATH=os.environ["PATH"], HOME=tmp, GIT_CONFIG_NOSYSTEM="1",
                       GIT_CONFIG_GLOBAL="/dev/null",GIT_TERMINAL_PROMPT="0")
            if helper:
                env["GIT_ASKPASS"]=str(helper)
            def git(*args):
                return subprocess.check_output(["git","-c","core.hooksPath=/dev/null",
                    "-c","credential.helper=","-c","http.followRedirects=false",*args],
                    cwd=repo,env=env,timeout=90,stderr=subprocess.DEVNULL).strip()
            git("init","-q","-b","main")
            git("fetch","--no-tags",url,"refs/heads/main")
            tip = git("rev-parse","FETCH_HEAD").decode()
            git("merge-base","--is-ancestor",revision,tip)
            paths = changed(repo/".git",revision,tip)
            if any(map(build_input,paths)):
                return "stale"
            git("checkout","-q","--detach",tip)
            if any(p.is_symlink() for p in (repo/"kubernetes").rglob("*")) or (repo/"kubernetes").is_symlink():
                raise ValueError("Symlink in manifest tree")
            path = repo/FILE
            old = path.read_text()
            prev,prior = pair(old)
            if (revision,digest)==(prev,prior):
                return "unchanged"
            if git("rev-list","-1",revision+".."+tip,"--",str(OVERLAY)):
                return "stale"
            before = render(repo,tool)
            subprocess.run([str(tool),"edit","set","image","demo="+IMAGE+"@"+digest],
                           cwd=repo/OVERLAY,env={"PATH":env["PATH"],"HOME":tmp},check=True)
            path.write_text(path.read_text().replace('"'+prev+'"','"'+revision+'"'))
            if path.read_text()!=old.replace(prior,digest).replace('"'+prev+'"','"'+revision+'"'):
                raise ValueError("Unexpected overlay edits")
            def normalized(text):
                return re.sub(r'(kindops.dev/revision: )"([a-f0-9]{40})"',r"\1\2",text)
            if normalized(render(repo,tool))!=normalized(before.replace(prior,digest).replace(prev,revision)):
                raise ValueError("Unexpected rendered changes")
            git("add","--",str(FILE))
            if git("diff","--cached","--name-only","-z")!=str(FILE).encode()+b"\0":
                raise ValueError("Unexpected staged paths")
            git("-c","user.name="+login,"-c","user.email="+login+"@users.noreply.github.com",
                "commit","-qm",f"chore(deploy): update image to {revision} [skip ci]")
            try:
                (push or git)("push",url,"HEAD:refs/heads/main")
                return "promoted"
            except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
                if attempt==2:
                    raise SystemExit("Promotion denied or uncertain, inspect main before retry")
