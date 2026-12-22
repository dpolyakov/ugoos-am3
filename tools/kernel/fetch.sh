#!/usr/bin/env bash
set -euo pipefail
cache=${1:?archive directory required}
mkdir -p "$cache"
python3 - "$cache" <<'PY'
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

projects = {p.attrib['path']: p.attrib for p in ET.parse('manifests/am3.xml').findall('project')}
for name, path in [('kernel', 'linux-4.9-pie'), ('mali', 'kernel-modules/mali-driver'),
                   ('media', 'kernel-modules/media-pie')]:
    p = projects['kernel/amlogic/' + path]
    url = 'https://codeload.github.com/{name}/tar.gz/{revision}'.format(**p)
    subprocess.run(['curl', '--proto', '=https', '--retry', '3', '--max-time', '300',
                    '-fsSL', url, '-o', Path(sys.argv[1]) / (name + '.tgz')], check=True)
PY
sums=$PWD/tools/kernel/sources.sha256
cd "$cache"
sha256sum -c "$sums"
