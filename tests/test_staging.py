import os
import subprocess
import tempfile
import unittest
from pathlib import Path


class Stage(unittest.TestCase):
    def test_device_contract_checked_offline(self):
        result = subprocess.run(['python3', 'scripts/preflight.py'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('AM3 product links verified', result.stdout)

    def test_vendor_is_staged(self):
        script = Path('scripts/stage-am3.sh').read_text()
        self.assertIn('python3 scripts/stage_vendor.py "$1"', script)

    def test_reject_foreign_bundle_before_writing(self):
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d, 'lab.tar.gz')
            archive.write_bytes(b'wrong kernel')
            result = subprocess.run(['python3', 'scripts/stage_kernel.py', '--verify'],
                                    env=dict(os.environ, AM3_LAB=str(archive)),
                                    text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('invalid lab bundle', result.stderr)
    def test_refuse_non_android_root_without_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run(['bash', 'scripts/stage-am3.sh', d], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('invalid Android root', r.stderr)
            self.assertEqual(list(Path(d).iterdir()), [])
    def test_refuse_changed_donor(self):
        with tempfile.TemporaryDirectory() as d:
            gx = Path(d, 'device/amlogic/gx-common')
            gx.mkdir(parents=True)
            (gx / 'gx.mk').write_text('PRODUCT_PACKAGES += test')
            r = subprocess.run(['python3', 'scripts/preflight.py', '--donor', d],
                               capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('changed donor', r.stderr)
