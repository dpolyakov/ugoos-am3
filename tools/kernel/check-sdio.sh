#!/bin/bash
# Static contract for the pinned arm64 qcacld module, not proof of host readiness.
set -euo pipefail
for opt in MMC AMLOGIC_MMC AMLOGIC_WIFI; do
    grep -Fx "CONFIG_${opt}=y" "$2"
done
calls=$(aarch64-linux-gnu-objdump -dr -j .init.text "$1" | awk '
    /^[[:xdigit:]]+ <.*>:/ { init = ($2 == "<init_module>:") }
    init && $2 == "R_AARCH64_CALL26" && ($3 == "extern_wifi_set_enable" || $3 == "sdio_reinit") {print $3}')
[[ $calls == $'extern_wifi_set_enable\nextern_wifi_set_enable\nsdio_reinit' ]] || {
    echo "Unexpected WLAN init call order: $calls" >&2; exit 1
}
echo 'QCA9377: two power calls before SDIO rescan in init_module'