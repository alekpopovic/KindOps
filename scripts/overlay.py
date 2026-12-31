import re
import subprocess
from pathlib import Path

OVERLAY = Path("kubernetes/overlays/local")
FILE = OVERLAY/"kustomization.yaml"
IMAGE = "harbor.test:30443/lab/demo"


def pair(text):
    digests = re.findall(r'(?m)^- digest: (sha256:[a-f0-9]{64})$',text)
    revisions = re.findall(r'(?m)^ +kindops.dev/revision: "([a-f0-9]{40})"$',text)
    if len(digests)!=1 or len(revisions)!=1:
        raise ValueError("Missing or ambiguous image digest or revision")
    return revisions[0],digests[0]


def render(repo,tool):
    revision,digest = pair((repo/FILE).read_text())
    output = subprocess.check_output([str(tool),"build",str(repo/OVERLAY)],text=True)
    if output.count("image: "+IMAGE+"@"+digest)!=1 or revision not in output:
        raise ValueError("Unexpected rendered image or revision")
    return output
