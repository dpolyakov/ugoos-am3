"""Offline gates for a fresh, all-groups AM3 checkout."""
from pathlib import Path
import re
import shutil
import sys
import xml.etree.ElementTree as ET

LOCK = Path(__file__).resolve().parents[2] / 'manifests'


def capacity(free, available):
    if free < 500 * 2**30 or available < 60 * 2**30:
        raise ValueError('need 500 GiB free disk and 60 GiB available memory')


def collect(index, nodes):
    for node in nodes:
        name = node.attrib['name']
        path = node.get('path', name)
        sha = node.attrib['revision']
        if not path or path in index or not re.fullmatch('[a-f0-9]{40}', sha) or not int(sha, 16):
            raise ValueError(f'duplicate path or invalid pin: {path}')
        index[path] = (name, sha)


def expected():
    pins = {}
    for file, tag, count in [('am3.xml', 'project', 14),
                             ('lineage-branches.xml', 'extend-project', 286),
                             ('aosp-tags.xml', 'extend-project', 967)]:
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
    else:
        sys.exit('unknown gate')
