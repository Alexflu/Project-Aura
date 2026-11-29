import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.unreal_runtime_smoke import read_samples


class TelemetryReadTests(unittest.TestCase):
    def test_writer_lock_recovers_without_losing_complete_samples(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'runtime.jsonl'
            path.write_text('{"frame":1}\n{"frame":2}\n{"partial":',encoding='utf-8')
            original=Path.read_text
            locked=True

            def read(candidate,**kwargs):
                nonlocal locked
                if locked:
                    locked=False
                    raise PermissionError('Native writer is appending')
                return original(candidate,**kwargs)

            with patch.object(Path,'read_text',read), patch('tools.unreal_runtime_smoke.time.sleep'):
                self.assertEqual(read_samples(path),[{'frame':1},{'frame':2}])

    def test_persistent_access_error_fails_instead_of_hiding_missing_telemetry(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'runtime.jsonl'
            path.write_text(json.dumps({'frame':1})+'\n',encoding='utf-8')
            with patch.object(Path,'read_text',side_effect=PermissionError('Denied')) as read, \
                 patch('tools.unreal_runtime_smoke.time.sleep') as sleep:
                with self.assertRaises(PermissionError):
                    read_samples(path)
                self.assertLessEqual(read.call_count,10)
                self.assertLess(sum(call.args[0] for call in sleep.call_args_list),.1)


if __name__=='__main__':unittest.main()
