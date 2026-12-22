"""Resolve public LineageOS heads only, not a complete repo manifest lock."""
import argparse
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path


def parse_refs(text, requested):
    found = {}
    for line in text.splitlines():
        sha, ref = line.split('\t')
        if ref not in requested or ref in found:
            raise ValueError(f'unexpected or duplicate ref: {ref}')
        if not re.fullmatch('[a-f0-9]{40}', sha) or sha == '0' * 40:
            raise ValueError(f'invalid SHA for {ref}')
        found[ref] = sha
    if found.keys() != set(requested):
        raise ValueError(f'missing refs: {sorted(set(requested) - found.keys())}')
    return found


def query(name, refs):
    url = f'https://github.com/{name}.git'
    result = subprocess.run(
        ['git', '-c', 'http.followRedirects=false', 'ls-remote', '--exit-code',
         '--refs', '--heads', url, *sorted(refs)],
        env={'PATH': os.environ['PATH'], 'HOME': '/dev/null', 'GIT_CONFIG_NOSYSTEM': '1',
             'GIT_TERMINAL_PROMPT': '0', 'GIT_CONFIG_GLOBAL': '/dev/null'},
        capture_output=True, text=True, timeout=20, check=True)
    return parse_refs(result.stdout, refs)


def resolve(plan, limit, lookup):
    found = {}
    failures = 0
    queue = sorted(plan)
    for i, name in enumerate(queue):
        if i >= limit:
            break
        if i:
            time.sleep(0.25)
        try:
            found[name] = lookup(name, plan[name])
            failures = 0
        except (ValueError, subprocess.SubprocessError) as error:
            detail = str(getattr(error, 'stderr', '') or error)
            print(f'{name}: {detail.strip()}', file=sys.stderr)
            failures += 1
            if failures == 3 or '429' in detail or '403' in detail:
                break
            if i < len(plan) and isinstance(error, subprocess.SubprocessError):
                queue.append(name)  # one retry at the end, within the same budget
    return found


BASE = {
    'default.xml': 'a873a8dbd2e509d28dc141b79580be5877abc8dec823ac11596c4a8a60ee1178',
    'snippets/lineage.xml': 'fd3fb3e2d834e97ea745c5124ae0c92a7b4690ddf0f980b2076f5a1e1cb3ca49',
    'snippets/pixel.xml': 'a1da11cdd096fb7a81d03b0343bdfb1b6a48d7bc131cc96caa4248e024a33d08',
}


def load(directory, *, tags=False):
    subprocess.run([sys.executable, 'scripts/check.py', 'manifests/am3.xml'],
                   check=True, stdout=subprocess.DEVNULL)
    if Path('manifests/base.rev').read_text().strip() != '94db818db9400ddc7e53ae20f2247278d89c259a':
        raise ValueError('review new LineageOS base before resolving')
    parts = []
    for filename, digest in BASE.items():
        data = (directory / filename).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f'wrong base XML: {filename}')
        parts.append(ET.fromstring(data))
    return inventory(parts + [ET.parse('manifests/am3.xml').getroot()], tags=tags)


def inventory(parts, *, tags=False):
    default, = parts[0].findall('default')
    remotes = {r.attrib['name']: r for part in parts for r in part.findall('remote')}
    paths = set()
    plan = defaultdict(lambda: defaultdict(dict))
    for part in parts:
        for p in part.findall('project'):
            name = p.attrib['name']
            path = p.get('path', name)
            if path in paths:
                raise ValueError(f'duplicate path: {path}')
            paths.add(path)
            remote = remotes[p.get('remote', default.attrib['remote'])]
            rev = p.get('revision') or remote.get('revision') or default.attrib['revision']
            if tags and rev.startswith('refs/tags/'):
                if (remote.get('name') != 'aosp'
                        or remote.get('fetch') != 'https://android.googlesource.com'
                        or not all(re.fullmatch(r'[A-Za-z0-9_+-][A-Za-z0-9_.+-]*', part)
                                   for part in name.split('/'))
                        or not re.fullmatch(r'refs/tags/android-[0-9.]+_r[0-9.]+', rev)):
                    raise ValueError(f'unexpected tag source: {name} {rev}')
                plan[name][rev][path] = rev
            if tags or rev.startswith('refs/tags/') or re.fullmatch('[a-f0-9]{40}', rev):
                continue
            if (remote.get('name') != 'github' or remote.get('fetch') != '..'
                    or not re.fullmatch(r'LineageOS/[A-Za-z0-9_][A-Za-z0-9._-]*', name)):
                raise ValueError(f'unexpected branch source: {name}')
            branch = rev.removeprefix('refs/heads/')
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*', branch):
                raise ValueError(f'unsupported branch: {rev}')
            plan[name]['refs/heads/' + branch][path] = rev
    return plan


def overlay(plan, found):
    if not plan or plan.keys() != found.keys():
        raise ValueError('incomplete repository set')
    root = ET.Element('manifest')
    for name in sorted(plan):
        if plan[name].keys() != found[name].keys():
            raise ValueError(f'wrong ref set for {name}')
        for ref, paths in sorted(plan[name].items()):
            sha = found[name][ref]
            if not re.fullmatch('[a-f0-9]{40}', sha) or sha == '0' * 40:
                raise ValueError(f'invalid SHA for {name} {ref}')
            for path, original in sorted(paths.items()):
                ET.SubElement(root, 'extend-project', {
                    'name': name, 'path': path, 'revision': sha, 'upstream': ref,
                    'dest-branch': original, 'base-rev': original,
                })
    ET.indent(root)
    return ET.tostring(root, encoding='unicode') + '\n'


def verify(plan, data):
    found = defaultdict(dict)
    for row in ET.fromstring(data):
        found[row.attrib['name']][row.attrib['upstream']] = row.attrib['revision']
    if data != overlay(plan, found):
        raise ValueError('noncanonical overlay or wrong checkout metadata')


def publish(plan, found, output):
    data = overlay(plan, found)
    verify(plan, data)
    with tempfile.NamedTemporaryFile(dir=output.parent, mode='w') as tmp:
        tmp.write(data)
        tmp.flush()
        os.link(tmp.name, output)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='pinned LineageOS XML directory')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--verify', type=Path, metavar='XML', help='check overlay offline')
    mode.add_argument('--online', type=Path, metavar='NEW_XML', help='query public Git refs')
    parser.add_argument('--limit', type=int, help='maximum ls-remote calls including retries (1..260)')
    args = parser.parse_args(argv)
    if args.online and not 1 <= (args.limit or 0) <= 260:
        parser.error('--online requires --limit 1..260')
    if not args.online and args.limit is not None:
        parser.error('--limit requires --online')
    plan = load(args.directory)
    total = sum(map(len, plan.values()))
    print(f'repositories={len(plan)} branch_refs={total}')
    if args.verify:
        verify(plan, args.verify.read_text())
        print('branch overlay matches base structure (offline)')
    if args.online:
        if args.online.exists() or not args.online.parent.is_dir():
            raise ValueError('provide a new file in an existing directory')
        found = resolve(plan, args.limit, query)
        print(f'resolved={sum(map(len, found.values()))}/{total}')
        publish(plan, found, args.online)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, ET.ParseError, subprocess.SubprocessError) as error:
        sys.exit(f'branch overlay failed: {error}')
