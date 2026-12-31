import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from controllers import docs, artifact, ROOT, image


class Controllers(unittest.TestCase):
    def test_probe(self):
        self.assertIn("@sha256:",image("busybox"))
        self.assertEqual(docs((ROOT/"deploy/tekton/smoke.yaml").read_bytes())[0]["kind"],"TaskRun")

    def test_crd(self):
        if not (ROOT/"KindOps/.local/cache/pipeline.yaml").exists():
            self.skipTest("make fetch first")
        crd = next(d for d in docs(artifact("pipeline.yaml").read_bytes())
                   if d["metadata"]["name"]=="pipelineruns.tekton.dev")
        v = next(v for v in crd["spec"]["versions"] if v["name"]=="v1" and v["served"])
        spec = v["schema"]["openAPIV3Schema"]["properties"]["spec"]["properties"]
        self.assertIn("serviceAccountName",spec["taskRunSpecs"]["items"]["properties"])
