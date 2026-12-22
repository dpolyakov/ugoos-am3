import subprocess
import sys
import unittest


def lint(data):
    return subprocess.run([sys.executable, 'scripts/lint_external.py'], input=data,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


class ExternalLint(unittest.TestCase):
    def test_findings(self):
        samples = {
            'storage': ['root=/dev/mmcblk0p18', 'd0074000.emmc', '/dev/block/data',
                        '/dev/dtb', '/dev/bootloader', 'by-name/misc', 'mmcblk2boot0',
                        '/dev/system', '/dev/recovery', '/dev/tee', 'PARTUUID=unknown', '/mnt/vendor/param', '/data/log'],
            'mount': ['mount_all', 'swapon_all', 'check,formattable', 'rw,noatime', 'fsck.ext4'],
            'environment': ['saveenv', 'ENV  save', 'fw_setenv', 'setenv',
                            'ubootenv.var.test', '/dev/env', 'env default -a', 'env_save', 'uboot_env', 'save_env'],
            'write': ['mmc write', 'store erase', 'erase_bootloader = 1', 'aml_sdc_burn',
                      'dd', 'mkfs.ext4', 'flash_erase', 'package_extract_file', 'wipe_data', 'sdc_update', 'aml_autoscript', 'mmc_write', 'reboot update'],
            'indirect': ['run ${cmd}', 'source', 'import', 'exec', 'service', 's\\\naveenv'],
        }
        for rule, lines in samples.items():
            result = lint(('\n'.join(lines) + '\n').encode())
            self.assertEqual(result.returncode, 1)
            for i, line in enumerate(lines, 1):
                self.assertIn(f'{i}: {rule}\n'.encode(), result.stdout, line)

    def test_no_permission(self):
        result = lint(b'# saveenv\r\nconsole=tty0 ro\r\n')
        self.assertEqual(result.returncode, 0)
        self.assertIn(b'NO-GO', result.stdout)

    def test_refuse_unscannable(self):
        for data in (b'', b' # only\n', b'\xff', b'ro\x00', b'ro\x1b', b'x' * 1048577):
            self.assertEqual(lint(data).returncode, 2)

    def test_no_echo_or_inline_comment_bypass(self):
        result = lint(b'opt=redacted#x;saveenv\n')
        self.assertEqual(result.returncode, 1)
        self.assertNotIn(b'redacted', result.stdout)
