import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
import verify


class Delivery(unittest.TestCase):
    def test_old_pods(self):
        pods=[{"metadata":{"uid":x}} for x in ("a","b")]
        with self.assertRaisesRegex(ValueError,"Old"):
            verify.check_pods(pods,[],{"pods":["a"]},"sha","digest")

    def test_index_and_children(self):
        pods=[dict(metadata=dict(uid=x,name=x,ownerReferences=[dict(uid="new")]),
                   spec=dict(containers=[dict(name="demo",image=verify.IMAGE+"@index")]),
                   status=dict(conditions=[dict(type="Ready",status="True")],
                               containerStatuses=[dict(imageID="child")])) for x in ("a","b")]
        slices=dict(items=[dict(endpoints=[dict(targetRef=dict(uid=x),conditions=dict(ready=True)) for x in "ab"])])
        with patch.object(verify,"kube",return_value=b"sha") as proxy,patch.object(verify,"get",return_value=slices):
            verify.check_pods(pods,[dict(metadata=dict(uid="new"))],dict(pods=[],sets=[]),"sha","index")
            self.assertEqual(proxy.call_count,2)

    def test_failure_preserves_state(self):
        import recovery
        pods=[dict(metadata=dict(uid=x,name=x),status=dict(conditions=[dict(type="Ready",status="True")])) for x in "ab"]
        runs=[dict(metadata=dict(uid="r"),status=dict(conditions=[dict(type="Succeeded",status="False")]))]
        with patch.multiple(recovery,config=lambda:dict(source="test/demo"),fresh=lambda s:"tip",
                            current=lambda:(pods,[]),initial=lambda text:("old","hash"),git=lambda *args:"",
                            get=lambda *args:dict(items=runs),kube=lambda *args:b"old"),patch.object(
                            recovery,"private") as state:
            state.return_value.read_bytes.return_value=b'{"pods":["a","b"],"runs":[],"tip":"before"}'
            recovery.check("failure")
            with self.assertRaises(SystemExit):
                recovery.check("rejection")
