import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class Manifest(unittest.TestCase):
    def check(self, path):
        return subprocess.run([sys.executable, 'scripts/check.py', str(path)],
                              capture_output=True, text=True)

    def test_device_lock(self):
        result = self.check('manifests/am3.xml')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('14 projects', result.stdout)
    def test_rejects_moving_branch(self):
        import re
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'bad.xml'
            xml = Path('manifests/am3.xml').read_text()
            path.write_text(re.sub('revision="[a-f0-9]+"', 'revision="lineage-20"', xml, count=1))
            self.assertIn('invalid revision', self.check(path).stderr)
    def test_partial_manifest_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'empty.xml'
            path.write_text('<manifest/>')
            self.assertNotEqual(self.check(path).returncode, 0)
