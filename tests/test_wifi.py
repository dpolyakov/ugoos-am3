import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class WifiABI(unittest.TestCase):
    def test_require_complete_matching_imports(self):
        with TemporaryDirectory() as d:
            symbols = Path(d) / 'Module.symvers'
            symbols.write_text('0x00000001 module_layout vmlinux\n0x00000002 sdio_enable_func vmlinux\n')
            good = '0x00000001 module_layout\n0x00000002 sdio_enable_func\n'
            for data in [good, '', good.replace('02 ', '03 '), good.replace('sdio_enable_func', 'missing'), good.splitlines()[1]]:
                with self.subTest(data=data):
                    result = subprocess.run(['bash', 'tools/kernel/verify-crc.sh', symbols], input=data, text=True, capture_output=True)
                    self.assertEqual(result.returncode == 0, data == good, result.stderr)
