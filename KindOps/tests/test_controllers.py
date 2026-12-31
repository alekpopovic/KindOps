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

    def test_private_terminal(self):
        import ui
        from unittest.mock import patch
        with patch.object(ui.sys.stdout,"isatty",return_value=False), patch.object(ui,"kube") as get:
            with self.assertRaises(SystemExit):
                ui.login()
            get.assert_not_called()

    def test_roles(self):
        roles = docs((ROOT/"deploy/rbac/access.yaml").read_bytes())
        self.assertEqual([s["metadata"]["name"] for s in roles if s.get("automountServiceAccountToken")],["listener"])
        rules = [r for role in roles for r in role.get("rules",[]) if "secrets" in r["resources"]]
        self.assertEqual([(r["resourceNames"],r["verbs"]) for r in rules],[(["github-hook"],["get"])])
