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
    magic=$(modinfo -F vermagic "$file")
    if [[ $name == mali_kbase ]]; then reference_magic=$magic; fi
    actual=${magic%% *}
    if [[ "$actual" != "$release" ]]; then
        echo "$name: expected vermagic release $release, got $actual" >&2
        exit 1
    fi
done
wifi=qca/wlan.ko
aarch64-linux-gnu-readelf -h "$wifi" | grep -q AArch64
test "$(modinfo -F vermagic "$wifi")" = "$reference_magic"
modinfo -F alias "$wifi" | grep -Fx 'sdio:c*v0271d0701*'
bash /tools/check-sdio.sh "$wifi" out/.config
modprobe --show-modversions "$wifi" | bash /tools/verify-crc.sh out/Module.symvers
aarch64-linux-gnu-nm -u "$wifi" | awk '
    NR==FNR { exports[$2]=1; next }
    $1=="U" && !($2 in exports) {print "Unresolved:", $2; bad=1}
    END {exit bad+0}' out/Module.symvers -
{ sha256sum "$image" out/.config out/Module.symvers "$wifi"; find mali/t83x media/drivers -name '*.ko' -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum; } > SHA256SUMS
sha256sum -c SHA256SUMS
