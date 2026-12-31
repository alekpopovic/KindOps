import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from pipeline import manual,ROOT,STATE
from controllers import docs,artifact


class Pipeline(unittest.TestCase):
    def test_run(self):
        with self.assertRaises(SystemExit):
            manual("main")
        spec=manual("a"*40)["spec"]
        self.assertEqual([s["serviceAccountName"] for s in spec["taskRunSpecs"]],["checkout","build","publisher"])
        self.assertNotIn("workspaces",docs((ROOT/"tekton/tasks/promote.yaml").read_bytes())[0]["spec"])

    def test_schema(self):
        if not (STATE/"cache/pipeline.yaml").exists():
            self.skipTest("make fetch first")
        import jsonschema
        schemas={c["spec"]["names"]["kind"]:v["schema"]["openAPIV3Schema"] for c in
                 docs(artifact("pipeline.yaml").read_bytes()) if c["kind"]=="CustomResourceDefinition"
                 for v in c["spec"]["versions"] if v["name"]=="v1"}
        for file in (ROOT/"tekton").glob("*/*.yaml"):
            for obj in docs(file.read_bytes()):
                if obj["kind"] in schemas:
                    jsonschema.Draft4Validator(schemas[obj["kind"]]).validate(obj)

    def test_trigger(self):
        template=docs((ROOT/"tekton/triggers/template.yaml").read_bytes())[0]
        run=template["spec"]["resourcetemplates"][0]
        self.assertEqual(run["metadata"]["name"],"push-$(tt.params.revision)")
        spec=manual("a"*40)["spec"]
        spec["params"]=run["spec"]["params"]
        self.assertEqual(run["spec"],spec)
        if (STATE/"cache/triggers.yaml").exists():
            import jsonschema
            for c in docs(artifact("triggers.yaml").read_bytes()):
                if c["kind"]!="CustomResourceDefinition":
                    continue
                for f in (ROOT/"tekton/triggers").glob("*.yaml"):
                    obj=docs(f.read_bytes())[0]
                    if c["spec"]["names"]["kind"]==obj["kind"]:
                        v=next(v for v in c["spec"]["versions"] if v["name"]=="v1beta1")
                        jsonschema.Draft4Validator(v["schema"]["openAPIV3Schema"]).validate(obj)
