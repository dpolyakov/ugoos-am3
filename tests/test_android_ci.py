"""Offline controls only: never launch repo, envsetup or a build."""
from pathlib import Path
import subprocess
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


class AndroidCI(unittest.TestCase):
    def test_incomplete_or_unwanted_outputs_are_not_lite(self):
        from tools.android.verify import lite
        paths = {'system/app/TVLauncherNoGMS.apk', 'system/app/LeanbackIME.apk',
                 'system/priv-app/TvSettings.apk', 'system/product/app/webview.apk',
                 'vendor/lib/modules/wlan.ko', 'vendor/lib/modules/mali_kbase.ko',
                 'vendor/lib/egl/libGLES_mali.so', 'vendor/lib/hw/gralloc.amlogic.so',
                 'vendor/lib/hw/hwcomposer.amlogic.so'}
        lite(paths)
        for item in paths:
            with self.assertRaises(ValueError):
                lite(paths - {item})
        for extra in ('system/app/PrebuiltGmsCore.apk', 'vendor/etc/wifi/6255/fw_bcm43455.bin',
                      'system/app/Phonesky.apk', 'boot.img', 'recovery.img', 'lineage-ota.zip'):
            with self.assertRaises(ValueError):
                lite(paths | {extra})

    def test_missing_lfs_payload(self):
        import tempfile
        from tools.android.verify import payload
        with tempfile.TemporaryDirectory() as d:
            f = Path(d, 'test.bin')
            f.write_bytes(b'version https://git-lfs.github.com/spec/v1\n')
            with self.assertRaises(ValueError):
                payload(f)

    def test_denied_before_runner_setup(self):
        entry = ROOT / 'tools/android/run.sh'
        self.assertTrue(entry.is_file())
        valid = dict(GITHUB_EVENT_NAME='workflow_dispatch', GITHUB_REF='refs/heads/main',
                     GITHUB_REPOSITORY='dpolyakov/ugoos-am3', GITHUB_ACTOR='dpolyakov',
                     GITHUB_TRIGGERING_ACTOR='dpolyakov', GITHUB_RUN_ATTEMPT='1',
                     AM3_APPROVED_SHA='a' * 40, GITHUB_SHA='a' * 40, AM3_CONFIRM='true',
                     RUNNER_OS='Linux', RUNNER_ARCH='X64', RUNNER_ENVIRONMENT='self-hosted')
        cases = [(key, '') for key in valid] + [
            ('GITHUB_EVENT_NAME', 'pull_request'), ('GITHUB_REF', 'refs/heads/not-main'),
            ('GITHUB_REPOSITORY', 'someone/ugoos-am3'), ('GITHUB_ACTOR', 'someone'),
            ('GITHUB_TRIGGERING_ACTOR', 'someone'), ('GITHUB_RUN_ATTEMPT', '2'),
            ('AM3_APPROVED_SHA', 'b' * 40), ('AM3_CONFIRM', 'false'),
            ('RUNNER_ENVIRONMENT', 'github-hosted'), ('RUNNER_ARCH', 'ARM64')]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                result = subprocess.run(['/bin/bash', str(entry)], cwd=ROOT, capture_output=True,
                                        env={**valid, key: value})
                self.assertEqual(result.returncode, 77)

    def test_capacity(self):
        from tools.android.verify import capacity
        gib = 2 ** 30
        capacity(500 * gib, 60 * gib)
        for disk, ram in [(499, 64), (500, 59)]:
            with self.assertRaises(ValueError):
                capacity(disk * gib, ram * gib)

    def test_all_project_pins(self):
        from tools.android.verify import expected, compare
        pins = expected()
        self.assertEqual(len(pins), 1267)
        root = ET.Element('manifest')
        for path, (name, sha) in pins.items():
            ET.SubElement(root, 'project', path=path, name=name, revision=sha)
        compare(root, pins)
        item = root[-1]
        for key, value in [('revision', 'main'), ('revision', 'a' * 40),
                           ('path', 'elsewhere'), ('name', 'wrong')]:
            old = item.attrib[key]
            item.set(key, value)
            with self.assertRaises(ValueError):
                compare(root, pins)
            item.set(key, old)
        root.append(item)
        with self.assertRaises(ValueError):
            compare(root, pins)
        del root[-2:]
        with self.assertRaises(ValueError):
            compare(root, pins)

    def test_control_order(self):
        workflow = (ROOT / '.github/workflows/android.yml').read_text()
        for control in ['workflow_dispatch:', "github.repository == 'dpolyakov/ugoos-am3'",
                        "github.ref == 'refs/heads/main'", 'github.actor == github.repository_owner',
                        'github.triggering_actor == github.repository_owner',
                        'vars.AM3_ANDROID_SHA == github.sha', 'inputs.confirm',
                        'persist-credentials: false', 'default: false']:
            self.assertIn(control, workflow)
        for unsafe in ['pull_request', 'push:', 'secrets.', 'upload-artifact', 'write-all']:
            self.assertNotIn(unsafe, workflow)
        script = (ROOT / 'tools/android/run.sh').read_text()
        sequence = ['exit 77', 'verify.py capacity', 'python3 scripts/preflight.py',
                    'stage_kernel.py --verify', 'sha256sum -c', 'repo init', '--git-lfs',
                    'repo sync', 'repo manifest -r',
                    'verify.py manifest', 'bash scripts/stage-am3.sh "$ANDROID_ROOT"',
                    '--unshare-all --die-with-parent --new-session', 'roomservice.py', 'source build/envsetup.sh',
                    'lunch lineage_am3-userdebug', 'm -j4 nothing', 'm -j4 systemimage vendorimage',
                    'sha256sum system.img vendor.img']
        positions = [script.index(x) for x in sequence]
        self.assertEqual(positions, sorted(positions))