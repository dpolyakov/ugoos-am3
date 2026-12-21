#!/bin/bash
# Verify standalone build products inside the builder; never load the modules.
set -euo pipefail
cd /work
image=out/arch/arm64/boot/Image
# This vendor kernel uses UTS_RELEASEY, not UTS_RELEASE, in VERMAGIC_STRING.
release=$(awk '$2 == "UTS_RELEASEY" {gsub(/"/, "", $3); print $3}' out/include/generated/utsrelease.h)
test -n "$release" || { echo 'Missing Amlogic UTS_RELEASEY'; exit 1; }
echo "Checking kernel $(cat out/include/config/kernel.release), module release $release"
test -s "$image" && test -s out/Module.symvers || exit 1
test "$(od -An -tx1 -j56 -N4 "$image" | tr -d ' ')" = 41524d64
for name in mali_kbase amvdec_h264 amvdec_h265 amvdec_vp9; do
    file=$(find mali/t83x media/drivers -name "$name.ko" -print -quit)
    test -n "$file" || { echo "Missing $name"; exit 1; }
    aarch64-linux-gnu-readelf -h "$file" | grep -q AArch64
    actual=$(modinfo -F vermagic "$file" | cut -d' ' -f1)
    if [[ "$actual" != "$release" ]]; then
        echo "$name: expected vermagic release $release, got $actual" >&2
        exit 1
    fi
done
{ sha256sum "$image" out/.config out/Module.symvers; find mali/t83x media/drivers -name '*.ko' -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum; } > SHA256SUMS
sha256sum -c SHA256SUMS
