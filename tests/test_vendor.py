import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import stage_vendor


ROOT = Path(__file__).resolve().parents[1]
AM3 = ROOT / 'device/amlogic/am3'


class VendorStage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / 'vendor/amlogic/gx-common/gx-common-vendor.mk'
        self.path.parent.mkdir(parents=True)
        self.original = self.path.with_suffix('.original')
        self.original.write_bytes(b'local edits\n')

    def test_refuses_drift_and_symlinks(self):
        self.path.write_bytes(self.original.read_bytes())
        with self.assertRaises(ValueError):
            stage_vendor.stage(self.root)
        self.assertEqual(self.path.read_bytes(), self.original.read_bytes())
        self.path.unlink()
        self.path.symlink_to(self.original)
        with self.assertRaisesRegex(ValueError, 'symlink'):
            stage_vendor.stage(self.root)

    def test_only_donor_overlays_and_remote_removed(self):
        def entry(name):
            return (f'    vendor/amlogic/gx-common/proprietary/vendor/{name}:'
                    f'$(TARGET_COPY_OUT_VENDOR)/{name} ' + chr(92) + '\n').encode()

        keep = entry('lib/libOmxVideo.so') + entry('lib/hw/audio.primary.amlogic.so')
        donor = b''.join(map(entry, ['etc/init/init.hbg.remote.rc', 'etc/remote.txt',
                                     'etc/wifi/p2p_supplicant_overlay.conf',
                                     'etc/wifi/wpa_supplicant_overlay.conf']))
        self.path.write_bytes(donor + keep)
        with patch.object(stage_vendor, 'SOURCE', hashlib.sha256(donor + keep).hexdigest()), \
             patch.object(stage_vendor, 'RESULT', hashlib.sha256(keep).hexdigest()):
            stage_vendor.stage(self.root)
            stage_vendor.stage(self.root)
        self.assertEqual(self.path.read_bytes(), keep)


class VendorSelection(unittest.TestCase):
    def test_hertz_allowlist(self):
        text = (AM3 / 'vendor-am3.mk').read_text()
        entries = [line.strip().split()[0] for line in text.splitlines() if ':$(' in line]
        expected = {}
        for path in ('lib/egl/libGLES_mali.so', 'lib/hw/gralloc.amlogic.so',
                     'lib/hw/hwcomposer.amlogic.so', 'etc/tvconfig/pq/pq.db',
                     'etc/tvconfig/pq/pq_default.ini'):
            expected[path] = 'vendor/amlogic/hertz/proprietary/vendor/' + path
        for xml in ('media_profiles_V1_0.xml', 'media_codecs.xml',
                    'media_codecs_performance.xml'):
            expected['etc/' + xml] = 'device/amlogic/hertz/media/' + xml
        self.assertCountEqual(entries, [f'{src}:$(TARGET_COPY_OUT_VENDOR)/{dest}'
                                        for dest, src in expected.items()])
        self.assertNotRegex(text, r'inherit-product|hertz-vendor|bcm|qca|bootloader')
        self.assertIn('ifneq ($(PRODUCT_USE_SW_OMX),true)', text)

    def test_board_does_not_import_donor_identity(self):
        board = (AM3 / 'vendor-board.mk').read_text()
        self.assertNotRegex(board, r'hertz|vendor[.]prop|bootloader|bcm|qca')
        for value in ('TARGET_ARCH', 'TARGET_AMLOGIC_SOC', 'midgard'):
            self.assertIn(value, board)
