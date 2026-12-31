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
