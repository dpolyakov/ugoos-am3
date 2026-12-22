#!/bin/bash
# Only use isolated, disposable /work directories. No board or release images.
set -euo pipefail
cd /work
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
export KBUILD_BUILD_TIMESTAMP='Thu Jan 1 00:00:00 UTC 1970'
export KBUILD_BUILD_USER=am3 KBUILD_BUILD_HOST=builder KBUILD_BUILD_VERSION=1
export LC_ALL=C
jobs=${JOBS:-2}
flags=(-s -j"$jobs" HOSTCFLAGS=-fcommon KCFLAGS=-Wno-error)
if [[ ${1:-} != modules ]]; then
    cd linux
    patch --batch --forward --fuzz=0 -p1 < /tools/probe-lifetime.patch
    make -s O=/work/out meson64_defconfig
    # Optional debugging monitor: no GX backend in this config; keep DDR bandwidth.
    scripts/config --file ../out/.config --disable DEBUG_INFO --disable AMLOGIC_DMC_MONITOR
    make -s O=/work/out olddefconfig
    grep -Fx '# CONFIG_AMLOGIC_DMC_MONITOR is not set' ../out/.config
    grep -Fx 'CONFIG_AMLOGIC_DDR_BANDWIDTH=y' ../out/.config
    make "${flags[@]}" O=/work/out Image modules
    cd /work
    # Repeat only the vmlinux check without -S. No -o: preserve Module.symvers.
    (cd out && scripts/mod/modpost -m vmlinux.o) 2>&1 | tee modpost.log
    if grep -Fq 'Section mismatch' modpost.log; then exit 1; fi
    printf 'vmlinux.o: section mismatch check passed\n' >> modpost.log
fi
test -s out/Module.symvers
gpu=/work/mali/t83x/kernel/drivers/gpu/arm/midgard
make "${flags[@]}" -C out M="$gpu"     CONFIG_MALI_MIDGARD=m CONFIG_MALI_PLATFORM_DEVICETREE=y     CONFIG_MALI_MIDGARD_DVFS=y CONFIG_MALI_BACKEND=gpu     EXTRA_CFLAGS="-Wno-error -Wno-pointer-sign -I$gpu/backend/gpu -I$gpu/platform/devicetree -I$gpu/ipa -I$gpu -I/work/mali/dvalin/kernel/include -DCONFIG_MALI_PLATFORM_DEVICETREE -DCONFIG_MALI_MIDGARD_DVFS -DCONFIG_MALI_BACKEND=gpu" modules
mapfile -t codecs < <(grep -oE 'CONFIG_AMLOGIC_MEDIA_[A-Z0-9_]+=m' media/Android.mk)
test "${#codecs[@]}" -gt 0
make "${flags[@]}" -C out M=/work/media/drivers "${codecs[@]}"     EXTRA_CFLAGS='-Wno-error=pointer-sign -Wno-error=frame-larger-than= -Wno-error=missing-braces -I/work/media/drivers/include' modules
export SOURCE_DATE_EPOCH=0
make "${flags[@]}" -C out M=/work/qca MODNAME=wlan WLAN_ROOT=/work/qca \
    CONFIG_QCA_CLD_WLAN=m CONFIG_QCA_WIFI_ISOC=0 CONFIG_QCA_WIFI_2_0=1 \
    CONFIG_CLD_HL_SDIO_CORE=y WLAN_OPEN_SOURCE=1 modules
bash /tools/check.sh
