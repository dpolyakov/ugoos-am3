"""Reject suspect plaintext on stdin. Never interpret it or authorize boot."""
import re
import sys


RULES = {
    'storage': r'mmcblk|emmc|/dev/(?:block|dtb|boot|data|cache|misc|system|recovery|tee|param|vendor|metadata|mtd|sd[a-z]|mapper|ubi)'
               r'|by-name/|\b(?:part)?(?:uuid|label)\s*=|androidboot\.boot_devices?'
               r'|/(?:data|cache|metadata|persist|mnt/vendor/(?:param|tee))\b',
    'mount': r'\b(?:mount|mount_all|swapon|swapon_all|check|formattable|rw|remount|'
             r'fsck|e2fsck|resize2fs|voldmanaged|fileencryption|encryptable)\b',
    'environment': r'\benv\b|saveenv|setenv|editenv|defenv|\benv_|_env|ubootenv|bootenv',
    'write': r'\b(?:mmc|store|nand|spi|sf|gpt|bcb|dd|erase|flash|wipe|format|mkfs|mke2fs|'
             r'blkdiscard|fastboot|fatwrite|ext4write|write|write_raw_image|package_extract_file)\b'
             r'|mmc_|sdc_update|aml_autoscript|reboot\s+update|erase_|flash_|wipe_|aml_sdc_burn|aml_upgrade_package|burn_ex|update_engine',
    'indirect': r'[$`\\]|\b(?:run|source|import|exec|exec_start|service|eval|include|run_program)\b',
}


def main():
    print('NO-GO: lint only; no boot permission')
    limit = 1024 * 1024
    try:
        raw = sys.stdin.buffer.read(limit + 1)
        text = raw.decode('utf-8-sig')
    except (OSError, UnicodeError):
        print('Cannot read UTF-8 input')
        return 2
    if len(sys.argv) != 1 or len(raw) > limit or re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', text):
        print('Expected one plaintext config on stdin (max 1 MiB)')
        return 2
    seen = rejected = False
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        seen = True
        for name, pattern in RULES.items():
            if re.search(pattern, line, re.I):
                print(f'{number}: {name}')
                rejected = True
    if not seen:
        print('No config lines')
        return 2
    return int(rejected)


if __name__ == '__main__':
    sys.exit(main())
