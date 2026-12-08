"""Exercise the actual frozen companion and studio with disposable data."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aura import __version__

parser = argparse.ArgumentParser()
parser.add_argument('exe', type=Path)
parser.add_argument('--report', type=Path)
args = parser.parse_args()
with tempfile.TemporaryDirectory(prefix='aura-package-check-') as temp:
    report = (args.report or Path(temp) / 'result.json').resolve()
    process = subprocess.run([str(args.exe.resolve()), '--skip-update', '--release-check', str(report)],
                             timeout=90)
    result = json.loads(report.read_text(encoding='utf-8'))
    print(json.dumps(result, indent=2))
    assert process.returncode == 0 and result['ok'], result
    assert result['version'] == __version__, result
print('Packaged companion and private studio checks passed.')
