"""Stage an AM3 product in a fresh disposable checkout after revision verification."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

from stage_kernel import ROOT, verify

DEVICE = Path('device/amlogic/am3')
GX = Path('device/amlogic/gx-common')


def checked(root, path, digest):
    src = root / path
    if src.resolve() != src or hashlib.sha256(src.read_bytes()).hexdigest() != digest:
        raise SystemExit(f'changed donor or symlink: {path}')
    return src.read_text()


def adapt(root):
    gx = checked(root, GX / 'gx.mk',
                 '3d28fdae6f8ed0888c882c935f14c7a976d45195b35a90767fd2edfc7b7dfe8b')
    # hertz Android.mk gates factory.mk on TARGET_DEVICE == hertz. Pin that guard.
    checked(root, Path('device/amlogic/hertz/Android.mk'),
            'd5f8c825d9eeb878c9bf41bdfec209a6b776493f4ab3d1bfcf1dadd8d3a8a837')
    checked(root, GX / 'Android.mk',
            '1cc71022cd9c2ae3ff28171289957088f386a383d4f81d6c002676634226e84e')
    media = checked(root, GX / 'init-files/init.amlogic.media.rc',
                    '19b728c510532de495c626c810dcd8ac6a32b1281134f2e83ca7d3a570a43a4b')
    # The donor changes storage paths, assumes other modules and starts a TEE service.
    media = media.split('service tee_preload_fw', 1)[0].rstrip() + '\n'
    gx = (gx[:gx.index('# Init-Files')] + '## AM3: build-only; explicit media init\n'
          + 'PRODUCT_COPY_FILES += device/amlogic/am3/lab/init.amlogic.media.rc:'
            '$(TARGET_COPY_OUT_VENDOR)/etc/init/hw/init.amlogic.media.rc\n\n'
          + gx[gx.index('## Media firmware'):])
    first = gx.index('## Media firmware')
    gx = gx[:first] + gx[gx.index('## Media firmware', first + 1):]
    common = checked(root, Path('device/amlogic/common/amlogic.mk'),
                     '3972ac8b288099f47440c796fb0aa7bf0fff15f22e853d9875b65c9b884ee6d5')
    common = ''.join(line for line in common.splitlines(keepends=True)
                     if 'android.software.verified_boot.xml' not in line)
    manifest = ET.fromstring(checked(root, GX / 'manifest.xml',
        'ca225477bcbe4da86cf0b0ca48d8519a35669254d155185f354302c0e191ecc5'))
    # No camera. The no-TEE Keymaster 4.1 service installs its own fragment.
    for hal in manifest.findall('hal'):
        if hal.findtext('name') in ('android.hardware.camera.provider', 'android.hardware.keymaster'):
            manifest.remove(hal)
    vintf = ET.tostring(manifest, encoding='unicode') + '\n'
    if (re.search(r'fstab|mmcblk|optee-module|wifi_buildin|/dev/block|tee_preload_fw|keymaster@3', gx + media)
            or 'android.hardware.keymaster@4.1-service' not in common
            or 'verified_boot.xml' in common or 'camera.provider' in vintf or 'keymaster' in vintf):
        raise SystemExit('unexpected donor init/storage or HAL selection')
    return gx, media, common, vintf


def prepare(root, files):
    product = root / DEVICE
    if product.resolve() != product or product.exists():
        raise SystemExit('refusing existing or redirected product; use a fresh checkout')
    gx, media, common, vintf = adapt(root)
    local = ROOT / DEVICE
    modules = sorted(name for name in files if name.endswith('.ko'))
    init = media + (local / 'init.amlogic.rc').read_text()
    missing = set(re.findall(r'insmod\s+/vendor/lib/modules/(\S+)', init)) - set(modules)
    if missing:
        raise SystemExit(f'missing init modules: {sorted(missing)}')
    # Only explicit text inputs under source control, no raw device data.
    paths = subprocess.check_output(['git', 'ls-files', '--', str(DEVICE)], cwd=ROOT, text=True)
    sources = {}
    for name in paths.splitlines():
        src = ROOT / name
        if src.resolve() != src or b'\x00' in src.read_bytes():
            raise SystemExit(f'expected product text: {name}')
        sources[src.relative_to(local)] = src.read_bytes()
    if Path('AndroidProducts.mk') not in sources:
        raise SystemExit('missing tracked product')
    product.mkdir()
    for rel, data in sources.items():
        (product / rel).parent.mkdir(exist_ok=True, parents=True)
        (product / rel).write_bytes(data)
    lab = product / 'lab'
    lab.mkdir()
    for name, data in files.items():
        (lab / name).write_bytes(data)
    (lab / 'modules.mk').write_text(''.join(
        f'PRODUCT_COPY_FILES += {DEVICE}/lab/{name}:$(TARGET_COPY_OUT_VENDOR)/lib/modules/{name}\n'
        for name in modules))
    (lab / 'init.amlogic.media.rc').write_text(media)
    for dest, text in [(GX / 'gx.mk', gx), (GX / 'manifest.xml', vintf),
                       (Path('device/amlogic/common/amlogic.mk'), common)]:
        replacement = lab / 'staging.tmp'
        replacement.write_text(text)
        replacement.replace(root / dest)
    print('AM3 staged: build-only product, no donor fstab/bootloader')


if __name__ == '__main__':
    prepare(Path(sys.argv[1]).resolve(strict=True), verify())
