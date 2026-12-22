#!/usr/bin/env bash
set -euo pipefail
cache=${1:?archive directory required}
work=${2:?fresh build directory required}
sums=$PWD/tools/kernel/sources.sha256
(cd "$cache" && sha256sum -c "$sums")
mkdir "$work"
for name in kernel mali media; do
    dest=$work/${name/kernel/linux}
    mkdir "$dest"
    tar --no-same-owner -xf "$cache/$name.tgz" -C "$dest" --strip-components=1
done
mkdir "$work/qca"
tar --no-same-owner -xf "$cache/qca.tgz" -C "$work/qca" --strip-components=4 \
    --wildcards '*/AIO/drivers/qcacld-new/*' --exclude='*/firmware_bin/*'
test -s "$work/qca/Kbuild"
