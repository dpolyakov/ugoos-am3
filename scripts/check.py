import subprocess
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

projects = ET.parse(sys.argv[1]).findall('project')
paths = {p.attrib['path'] for p in projects}
if len(paths) != 14 or len(projects) != 14:
    sys.exit('expected 14 distinct project paths')
pins = [('LineageOS/android', Path('manifests/base.rev').read_text().strip())]
pins.extend((p.attrib['name'], p.attrib['revision']) for p in projects)
for name, revision in pins:
    if not re.fullmatch('[a-f0-9]{40}', revision):
        sys.exit(f'invalid revision: {name}')
print(f'{len(projects)} projects')

if '--online' in sys.argv:
    for name, revision in pins:
        if not re.fullmatch(r'(LineageOS|G12-Development|TheMuppets)/[A-Za-z0-9._-]+', name):
            sys.exit('unexpected repository')
        remote = subprocess.check_output(
            ['gh', 'api', f'repos/{name}/git/commits/{revision}', '--jq', '.sha'],
            text=True, timeout=30).strip()
        if remote != revision:
            sys.exit(f'unavailable commit: {name}')
    print(f'{len(pins)} verified')
