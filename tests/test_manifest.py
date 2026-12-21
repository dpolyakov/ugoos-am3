import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class Manifest(unittest.TestCase):
    xml = Path('manifests/am3.xml').read_text()

    def check(self, path):
        return subprocess.run([sys.executable, 'scripts/check.py', str(path)],
                              capture_output=True, text=True)

    def reject(self, xml, reason):
        self.assertNotEqual(xml, self.xml)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'bad.xml'
            path.write_text(xml)
            result = self.check(path)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(reason, result.stderr)

    def test_device_lock(self):
        result = self.check('manifests/am3.xml')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('projects', result.stdout)

    def test_invalid_revisions(self):
        for rev in ('lineage-20', '0' * 40):
            with self.subTest(rev=rev):
                self.reject(re.sub('revision="[a-f0-9]+"', f'revision="{rev}"', self.xml, count=1),
                            'invalid revision')

    def test_partial_manifest_fails_closed(self):
        self.reject('<manifest/>', 'manifest changed')

    def test_missing_kernel_path(self):
        self.reject(self.xml.replace('kernel/amlogic/linux-4.9-pie', 'wrong/path'), 'manifest changed')

    def test_changed_commit(self):
        self.reject(re.sub('revision="[a-f0-9]+"', 'revision="' + 'a' * 40 + '"', self.xml, count=1),
                    'manifest changed')
