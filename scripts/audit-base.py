"""Inventory the pinned Lineage source XML without a repo sync (not a resolver)."""
import collections
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

root = Path(sys.argv[1])
base = ET.parse(root / 'default.xml').getroot()
parts = [base] + [ET.parse(root / item.attrib['name']).getroot() for item in base.findall('include')]
local = ET.parse('manifests/am3.xml').getroot()
if any(part.findall('include') for part in parts[1:] + [local]):
    sys.exit('unexpected nested include')
if any(part.find('remove-project') is not None or part.find('extend-project') is not None
       for part in parts + [local]):
    sys.exit('manifest overrides require full repo resolution')
remote = {p.attrib['name']: p.get('revision') for part in parts + [local] for p in part.findall('remote')}
defaults = base.findall('default')
if len(defaults) != 1:
    sys.exit('expected one default')
default = defaults[0].attrib
paths = set()
counts = collections.Counter()
for part in parts + [local]:
    for project in part.findall('project'):
        path = project.get('path', project.attrib['name'])
        if path in paths:
            sys.exit(f'conflicting checkout: {path}')
        paths.add(path)
        origin = project.get('remote', default['remote'])
        rev = project.get('revision') or remote[origin] or default['revision']
        if re.fullmatch('[a-f0-9]{40}', rev):
            counts['sha'] += 1
        elif rev.startswith('refs/tags/'):
            counts['tag'] += 1
        else:
            counts['branch'] += 1
for required in ('device/google/atv', 'vendor/lineage', 'device/amlogic/hertz', 'vendor/amlogic/gx-common'):
    if required not in paths:
        sys.exit(f'missing checkout: {required}')
print(f"paths={len(paths)} sha={counts['sha']} tag={counts['tag']} branch={counts['branch']}")