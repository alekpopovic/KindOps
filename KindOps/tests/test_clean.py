import unittest
from pathlib import Path
import yaml


class Clean(unittest.TestCase):
    def test_only_build_auth_in_builder(self):
        root=Path(__file__).resolve().parents[2]
        for name,allowed in [("build",["lab-builder"]),("checkout",["source-reader"]),("promote",["promoter"])]:
            task=yaml.safe_load((root/"tekton/tasks"/(name+".yaml")).read_text())
            volumes=task["spec"]["volumes"]
            self.assertEqual([v["secret"]["secretName"] for v in volumes if "secret" in v],allowed)
            self.assertFalse(any("hostPath" in v for v in volumes))
            for step in task["spec"]["steps"]:
                self.assertIn("@sha256:",step["image"])
                self.assertFalse(step.get("securityContext",{}).get("privileged",False))

    def test_release_docs(self):
        root=Path(__file__).resolve().parents[2]
        targets=[t for line in (root/"Makefile").read_text().splitlines()
                 if line.startswith(".PHONY:") for t in line.split()[1:]]
        readme=(root/"README.md").read_text()
        for name in targets:
            self.assertIn("make "+name,readme)
