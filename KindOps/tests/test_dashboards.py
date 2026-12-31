import unittest,tempfile
from pathlib import Path
from unittest.mock import patch,MagicMock
import dashboards as d
class UI(unittest.TestCase):
    def test_missing(self):
        with tempfile.TemporaryDirectory() as path,patch.object(d,'STATE',Path(path)):
            with self.assertRaises(SystemExit):d.command()
    def test_foreign(self):
        with tempfile.TemporaryDirectory() as path,patch.object(d,'STATE',Path(path)),patch.object(d.subprocess,'check_output',side_effect=[b'{"current-context":"kind-kindops","contexts":[{"name":"kind-kindops"}]}','0'*36]):
            (Path(path)/'kubeconfig').touch()
            (Path(path)/'cluster.uid').write_text('lab')
            with self.assertRaises(SystemExit):d.command()
    def test_forwards_and_cleanup(self):
        a,b=MagicMock(),MagicMock()
        a.poll.return_value=b.poll.return_value=None
        with patch('sys.argv',['dashboards.py']),patch.object(d,'command',return_value=['kubectl']),patch.object(d,'listening',side_effect=[False,False,True,True]),patch.object(d,'report'),patch.object(d.socket,'gethostbyname',return_value='127.0.0.1'),patch.object(d.time,'sleep',side_effect=KeyboardInterrupt),patch.object(d.subprocess,'Popen',side_effect=[a,b]) as popen:
            d.main()
            for call,mapping in zip(popen.call_args_list,['18443:443','19090:9097']):
                self.assertIn('--address=127.0.0.1',call.args[0])
                self.assertEqual(call.args[0][-1],mapping)
            a.terminate.assert_called_once()
            b.terminate.assert_called_once()
