"""Stage an AM3 product in a fresh disposable checkout after revision verification."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys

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
          + gx[gx.index('## Keymaster'):])
    first = gx.index('## Media firmware')
    gx = gx[:first] + gx[gx.index('## Media firmware', first + 1):]
    return gx, media


def prepare(root, files):
    product = root / DEVICE
    if product.resolve() != product or product.exists():
        raise SystemExit('refusing existing or redirected product; use a fresh checkout')
    gx, media = adapt(root)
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
    replacement = lab / 'gx.tmp'
    replacement.write_text(gx)
    replacement.replace(root / GX / 'gx.mk')
    print('AM3 staged: build-only product, no donor fstab/bootloader')


if __name__ == '__main__':
    prepare(Path(sys.argv[1]).resolve(strict=True), verify())
