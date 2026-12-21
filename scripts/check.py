import hashlib
import subprocess
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

manifest = Path(sys.argv[1]).read_bytes()
base = Path('manifests/base.rev').read_bytes()
projects = ET.fromstring(manifest).findall('project')
pins = [('LineageOS/android', base.decode().strip())]
pins.extend((p.attrib['name'], p.attrib['revision']) for p in projects)
for name, revision in pins:
    if not re.fullmatch('[a-f0-9]{40}', revision) or revision == '0' * 40:
        sys.exit(f'invalid revision: {name}')
checksums = Path('manifests/SHA256SUMS').read_text().splitlines()
expected = {path: digest for digest, path in (line.split() for line in checksums)}
for path, data in [('manifests/am3.xml', manifest), ('manifests/base.rev', base)]:
    if hashlib.sha256(data).hexdigest() != expected.get(path):
        sys.exit(f'manifest changed: {path}; review the source pins')
if not projects or len({p.attrib['path'] for p in projects}) != len(projects):
    sys.exit('empty or duplicate project paths')
print(f'{len(projects)} projects')

if '--online' in sys.argv:
    for name, revision in pins:
        if not re.fullmatch(r'(LineageOS|G12-Development|TheMuppets)/[A-Za-z0-9._-]+', name):
            sys.exit('unexpected repository')
        remote_sha = subprocess.check_output(
            ['gh', 'api', f'repos/{name}/git/commits/{revision}', '--jq', '.sha'],
            text=True, timeout=30).strip()
        if remote_sha != revision:
            sys.exit(f'unavailable commit: {name}')
    print(f'{len(pins)} verified')
