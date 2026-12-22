"""Offline gates for a fresh, all-groups AM3 checkout."""
from pathlib import Path
import re
import shutil
import sys
import xml.etree.ElementTree as ET

LOCK = Path(__file__).resolve().parents[2] / 'manifests'
GRAPHICS = {'lib/egl/libGLES_mali.so', 'lib/hw/gralloc.amlogic.so', 'lib/hw/hwcomposer.amlogic.so'}
COUNTS = {'am3.xml': 14, 'lineage-branches.xml': 286, 'aosp-tags.xml': 967}


def payload(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError(f'not a regular payload: {path}')
    with path.open('rb') as stream:
        data = stream.read(80)
    if not data or data.startswith(b'version https://git-lfs.github.com/spec/'):
        raise ValueError(f'missing payload: {path}')
    if path.suffix == '.so' and (data[:6] != b'\x7fELF\x01\x01' or data[18:20] != b'\x28\x00'):
        raise ValueError(f'expected ARM32 ELF: {path}')
    if path.suffix == '.apk' and not data.startswith(b'PK\x03\x04'):
        raise ValueError(f'expected APK: {path}')


def lite(paths):
    names = {Path(p).name.lower() for p in paths if p.startswith('system/')}
    required = {'tvlaunchernogms.apk', 'leanbackime.apk', 'tvsettings.apk', 'webview.apk'}
    vendor = {'vendor/' + p for p in GRAPHICS} | {'vendor/lib/modules/wlan.ko',
                                                  'vendor/lib/modules/mali_kbase.ko'}
    if required - names or vendor - paths:
        raise ValueError(f'missing Lite components: {sorted((required - names) | (vendor - paths))}')
    for path in paths:
        if re.search(r'gmscore|phonesky|googleservicesframework|fw_bcm|bcmdhd|/6255/|/bcm\d|'
                     r'android.software.verified_boot.xml|^(?:boot|recovery|bootloader|vendor_boot|dtbo|vbmeta)\.img$|^[^/]*\.zip$', path, re.I):
            raise ValueError(f'unexpected Lite output: {path}')


def outputs(root):
    paths = {p.name for p in root.iterdir()}
    for partition in ('system', 'vendor'):
        base = root / partition
        if base.is_symlink() or not base.is_dir():
            raise ValueError(f'unexpected partition tree: {partition}')
        paths.update(str(p.relative_to(root)) for p in base.rglob('*'))
    lite(paths)
    for item in GRAPHICS:
        payload(root / 'vendor' / item)


def capacity(free, available):
    if free < 500 * 2**30 or available < 60 * 2**30:
        raise ValueError('need 500 GiB free disk and 60 GiB available memory')


def collect(index, nodes):
    for node in nodes:
        name = node.attrib['name']
        path = node.get('path', name)
        sha = node.attrib['revision']
        if (not path or path.startswith('/') or '..' in path.split('/') or path in index
                or not re.fullmatch('[a-f0-9]{40}', sha) or not int(sha, 16)):
            raise ValueError(f'duplicate path or invalid pin: {path}')
        index[path] = (name, sha)


def expected():
    pins = {}
    for file, count in COUNTS.items():
        tag = 'project' if file == 'am3.xml' else 'extend-project'
        nodes = ET.parse(LOCK / file).findall(tag)
        if len(nodes) != count:
            raise ValueError(f'unreviewed project count in {file}')
        collect(pins, nodes)
    return pins


def compare(root, pins):
    if root.tag != 'manifest' or any(root.find('.//' + tag) is not None for tag in
                                     ('include', 'submanifest', 'extend-project', 'remove-project',
                                      'project/project')):
        raise ValueError('expected flat resolved manifest')
    actual = {}
    collect(actual, root.findall('project'))
    if actual != pins:
        raise ValueError(f'checkout drift: {sorted(actual.items() ^ pins.items())}')


if __name__ == '__main__':
    mode, path = sys.argv[1:]
    if mode == 'capacity':
        mem = Path('/proc/meminfo').read_text()
        kb = re.search(r'^MemAvailable:\s+(\d+) kB$', mem, re.M)
        if not kb:
            sys.exit('no MemAvailable')
        capacity(shutil.disk_usage(path).free, int(kb[1]) * 1024)
    elif mode == 'manifest':
        compare(ET.parse(path).getroot(), expected())
    elif mode == 'inputs':
        root = Path(path)
        for item in GRAPHICS | {'etc/tvconfig/pq/pq.db', 'etc/tvconfig/pq/pq_default.ini'}:
            payload(root / 'vendor/amlogic/hertz/proprietary/vendor' / item)
        for item in ('external/chromium-webview/prebuilt/arm/webview.apk',
                     'device/lineage/atv/apps/TVLauncherNoGMS/TVLauncherNoGMS.apk',
                     'device/lineage/atv/apps/TVRecommendationsNoGMS/TVRecommendationsNoGMS.apk',
                     'kernel/amlogic/kernel-modules/media-pie/firmware/video_ucode.bin',
                     'kernel/amlogic/kernel-modules/media-pie/firmware/h264_enc.bin'):
            payload(root / item)
    elif mode == 'outputs':
        outputs(Path(path))
    else:
        sys.exit('unknown gate')
