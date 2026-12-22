"""Import only reviewed kernel payloads, never unpack paths from the tarball."""
import argparse
import hashlib
import os
from pathlib import Path
import tarfile

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / 'tools/kernel/lab.sha256'


def verify():
    source = Path(os.environ.get('AM3_LAB', Path.home() / '.cache/am3/lab.tar.gz'))
    pins = {name: digest for digest, name in
            (line.split() for line in LOCK.read_text().splitlines())}
    files = {}
    seen = set()
    try:
        with tarfile.open(source, 'r|gz') as archive:
            for entry in archive:
                name = entry.name
                if (not entry.isfile() or name in seen or entry.size > 64 << 20 or
                        name not in pins and name not in ('versions.txt', 'SHA256SUMS')):
                    raise ValueError(f'unexpected member: {name}')
                seen.add(name)
                data = archive.extractfile(entry).read()
                if name in pins and hashlib.sha256(data).hexdigest() != pins[name]:
                    raise ValueError(f'changed payload: {name}')
                if name == 'SHA256SUMS' and data != LOCK.read_bytes():
                    raise ValueError('unexpected inventory')
                if name.endswith(('.ko', '/Image', '.dtb')):
                    dest = Path(name).name
                    if dest in files:
                        raise ValueError(f'duplicate output: {dest}')
                    files[dest] = data
        if seen != set(pins) | {'versions.txt', 'SHA256SUMS'}:
            raise ValueError('missing files')
    except (OSError, EOFError, ValueError, tarfile.TarError) as error:
        raise SystemExit(f'invalid lab bundle: {error}') from error
    print(f'kernel: {len(pins)} hashes matched; {len(files)-2} modules + Image + lab DTB')
    return files


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', required=True, action='store_true')
    parser.parse_args()
    verify()
