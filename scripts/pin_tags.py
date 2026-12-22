"""Pin AOSP tags via Gitiles commit metadata, without fetching project trees."""
import argparse
import http.client
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

if __package__:
    from . import pin_branches as pins
else:
    import pin_branches as pins


def commit(raw):
    # /+log/refs/tags/... resolves to a commit, unlike the tag object in +refs.
    if not raw.startswith(b")]}'\n"):
        raise ValueError('missing Gitiles prefix')

    def unique(pairs):
        data = dict(pairs)
        if len(data) != len(pairs):
            raise ValueError('duplicate Gitiles field')
        return data

    page = json.loads(raw[5:], object_pairs_hook=unique)
    if not isinstance(page, dict) or not isinstance(page.get('log'), list) or len(page['log']) != 1:
        raise ValueError('expected exactly one log entry')
    obj = page['log'][0]
    if not isinstance(obj, dict) or not isinstance(obj.get('parents'), list):
        raise ValueError('not a commit')
    for key in ('commit', 'tree'):
        sha = obj.get(key)
        if not isinstance(sha, str) or not re.fullmatch('[a-f0-9]{40}', sha) or sha == '0' * 40:
            raise ValueError(f'invalid {key}')
    return obj['commit']


def query(name, ref):
    conn = http.client.HTTPSConnection('android.googlesource.com', timeout=20)
    try:
        conn.request('GET', f'/{name}/+log/{ref}?format=JSON&n=1')
        response = conn.getresponse()
        if response.status in (500, 502, 503, 504) and not response.getheader('Retry-After'):
            raise ConnectionError(f'HTTP {response.status}')
        if response.status != 200:
            raise ValueError(f'HTTP {response.status}')
        return commit(response.read(1024 * 1024))
    finally:
        conn.close()


def resolve(plan, cache, limit, lookup):
    found = defaultdict(dict)
    calls = 0
    cache.mkdir(parents=True, exist_ok=True)
    for name in sorted(plan):
        for ref in sorted(plan[name]):
            target = cache / name / (ref.split('/')[-1] + '.txt')
            if target.exists():
                found[name].update(pins.parse_refs(target.read_text(), {ref}))
                continue
            for attempt in range(3):
                if calls >= limit:
                    break
                if calls:
                    time.sleep(2**attempt if attempt else 0.4)
                calls += 1
                try:
                    sha = lookup(name, ref)
                except (OSError, http.client.HTTPException) as exc:
                    print(f'{name} {ref}: {exc}', file=sys.stderr)
                    if attempt == 2:
                        raise
                    continue
                except ValueError as exc:
                    raise ValueError(f'{name} {ref}: {exc}') from exc
                line = f'{sha}\t{ref}\n'
                found[name].update(pins.parse_refs(line, {ref}))
                target.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.NamedTemporaryFile(dir=target.parent, mode='w') as tmp:
                    tmp.write(line)
                    tmp.flush()
                    os.link(tmp.name, target)
                break
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='pinned LineageOS XML directory')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--verify', type=Path, metavar='XML')
    mode.add_argument('--online', type=Path, metavar='NEW_XML')
    parser.add_argument('--limit', type=int, help='maximum HTTPS calls including retries (1..1000)')
    parser.add_argument('--cache', type=Path, help='trusted local checkpoint directory')
    args = parser.parse_args(argv)
    if args.online and not 1 <= (args.limit or 0) <= 1000:
        parser.error('--online requires --limit 1..1000')
    if not args.online and (args.limit is not None or args.cache):
        parser.error('--limit and --cache require --online')
    plan = pins.load(args.directory, tags=True)
    total = sum(map(len, plan.values()))
    print(f'repositories={len(plan)} tag_refs={total}')
    if args.verify:
        pins.verify(plan, args.verify.read_text())
        print('tag overlay matches base structure (offline)')
    if args.online:
        if args.online.exists() or not args.online.parent.is_dir():
            raise ValueError('provide a new file in an existing directory')
        cache = args.cache or Path('.scratch/aosp-tags')
        found = resolve(plan, cache, args.limit, query)
        print(f'resolved={sum(map(len, found.values()))}/{total}')
        pins.publish(plan, found, args.online)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, ET.ParseError, subprocess.SubprocessError,
            http.client.HTTPException) as error:
        sys.exit(f'tag overlay failed: {error}')
