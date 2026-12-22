"""Read-only pre-sync AM3 checks. No repo sync, roomservice or device access."""
import argparse
import hashlib
from pathlib import Path
import re
import sys

import pin_branches
from stage_am3 import DEVICE, adapt
from stage_kernel import LOCK, ROOT
sys.path.insert(0, str(ROOT))
from tools.android.verify import COUNTS, expected


def require(ok, label):
    if not ok:
        raise SystemExit(f'preflight failed: {label}')


def inventory():
    sums = (ROOT / 'manifests/SHA256SUMS').read_text().splitlines()
    hashes = {path: digest for digest, path in (line.split() for line in sums)}
    require(len(sums) == len(COUNTS) + 1, 'manifest lock length')
    for name in ['base.rev', *COUNTS]:
        path = 'manifests/' + name
        data = (ROOT / path).read_bytes()
        require(hashes.get(path) == hashlib.sha256(data).hexdigest(), path)
    paths = set(expected())
    require({'vendor/lineage', 'device/google/atv', 'device/lineage/atv',
             'external/chromium-webview/prebuilt/arm', 'kernel/amlogic/linux-4.9-pie',
             'vendor/amlogic/gx-common', 'device/amlogic/gx-common', 'device/amlogic/hertz'}
            <= paths and str(DEVICE) not in paths, 'product dependencies')
    print(f'{len(paths)} unique pinned paths')
    return paths


def product(paths):
    local = ROOT / DEVICE
    links = set()
    for path in local.glob('*.mk'):
        text = path.read_text()
        for src in re.findall(r'(?:inherit-product,\s*|^include )([\w./-]+\.mk)', text, re.M):
            links.add(src)
            if src.startswith(str(DEVICE) + '/'):
                require(src == str(DEVICE / 'lab/modules.mk') or (ROOT / src).is_file(), src)
            else:
                require(any(src.startswith(p + '/') for p in paths), src)
    for file in ('vendor-am3.mk', 'kernel-am3.mk', 'vendor-board.mk', 'kernel-board.mk',
                 'device.mk', 'lab/modules.mk'):
        require(str(DEVICE / file) in links, 'disconnected ' + file)
    require((local / 'init.amlogic.rc').is_file(), 'missing AM3 init')
    require('lineage_am3-userdebug' in (local / 'AndroidProducts.mk').read_text(), 'lunch')
    print('AM3 product links verified')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base', type=Path, help='local pinned Lineage manifest directory')
    parser.add_argument('--donor', type=Path, help='root containing pinned device/amlogic/gx-common')
    args = parser.parse_args()
    require(Path.cwd().resolve() == ROOT, 'run from repository root')
    product(inventory())
    if args.base:
        for tags, filename in [(False, 'lineage-branches'), (True, 'aosp-tags')]:
            pin_branches.verify(pin_branches.load(args.base, tags=tags),
                                Path(f'manifests/{filename}.xml').read_text())
        print('base + both overlays verified')
    require(hashlib.sha256(LOCK.read_bytes()).hexdigest() ==
            '3bcf6435ebc09bb152f232fcda7d193de8d08ae3fe29862f8bb5943249b3d742', 'kernel hashes')
    if args.donor:
        adapt(args.donor.resolve())
        print('donor transformation checked in memory')
    print('static checks only; no build or boot')


if __name__ == '__main__':
    main()
