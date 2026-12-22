"""Read-only pre-sync AM3 checks. No repo sync, roomservice or device access."""
import argparse
import hashlib
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import pin_branches
from stage_am3 import DEVICE, adapt
from stage_kernel import LOCK, ROOT


def require(ok, label):
    if not ok:
        raise SystemExit(f'preflight failed: {label}')


def inventory():
    expected = {'am3.xml': 14, 'lineage-branches.xml': 286, 'aosp-tags.xml': 967}
    sums = (ROOT / 'manifests/SHA256SUMS').read_text().splitlines()
    hashes = {path: digest for digest, path in (line.split() for line in sums)}
    require(len(sums) == len(expected) + 1, 'manifest lock length')
    paths = set()
    for name in ['base.rev', *expected]:
        path = 'manifests/' + name
        data = (ROOT / path).read_bytes()
        require(hashes.get(path) == hashlib.sha256(data).hexdigest(), path)
        if name == 'base.rev':
            continue
        doc = ET.fromstring(data)
        projects = doc.findall('project' if name == 'am3.xml' else 'extend-project')
        require(len(projects) == expected[name], 'project count: ' + name)
        for entry in projects:
            dest, rev = entry.attrib['path'], entry.attrib['revision']
            require(re.fullmatch('[a-f0-9]{40}', rev) and rev != '0'*40, dest)
            require(dest and not dest.startswith('/') and '..' not in dest.split('/')
                    and dest not in paths, 'invalid or duplicate path: ' + dest)
            paths.add(dest)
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
        gx, media = adapt(args.donor.resolve())
        require(not re.search(r'fstab|mmcblk|optee-module|wifi_buildin|/dev/block|tee_preload_fw',
                              gx + media), 'donor init/storage')
        print('donor transformation checked in memory')
    print('static checks only; no build or boot')


if __name__ == '__main__':
    main()
