"""Trim the pinned GX product in a disposable AM3 Android checkout only."""

import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile


# TheMuppets/proprietary_vendor_amlogic_gx-common @ 001159e6
SOURCE = "e523352774ff47e5b052cf3c2495a4db7eef992029c00a1983c54e366ed6e94b"
RESULT = "ac4a07ae8f5ec4fe1415f24f7de9aeae1d7cfe0d69bbe8c02a771e0f31adc01e"
DROP = (
    b"etc/init/init.hbg.remote.rc",
    b"etc/remote.txt",
    b"etc/wifi/p2p_supplicant_overlay.conf",
    b"etc/wifi/wpa_supplicant_overlay.conf",
)


def stage(root: Path) -> None:
    path = root.resolve(strict=True) / "vendor/amlogic/gx-common/gx-common-vendor.mk"
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(f"not a regular staging file or symlink in path: {path}")
    data = path.read_bytes()
    digest = sha256(data).hexdigest()
    if digest == RESULT:
        return
    if digest != SOURCE:
        raise ValueError(f"unexpected GX vendor makefile: {path}")
    prefixes = tuple(b"    vendor/amlogic/gx-common/proprietary/vendor/" + name + b":"
                     for name in DROP)
    result = b"".join(line for line in data.splitlines(keepends=True)
                      if not line.startswith(prefixes))
    if sha256(result).hexdigest() != RESULT:
        raise ValueError("unexpected vendor transformation")
    # Replace instead of modifying a potentially hard-linked source inode.
    with NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(result)
            out.close()
            tmp.chmod(0o644)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("android_root", type=Path)
    try:
        stage(parser.parse_args().android_root)
    except (OSError, ValueError) as error:
        parser.error(str(error))
