#!/bin/bash
# Exercise the checker on a real build; never mutate the supplied blob.
set -euo pipefail
src=${1:?pass an AM3 lab dtb}
checker=$(dirname "$0")/check-dtb.sh
bash "$checker" "$src"
copy=$(mktemp)
trap 'rm -f "$copy"' EXIT
count=0
reject() {
    local output
    if output=$(bash "$checker" "$copy" 2>&1); then
        echo "Accepted mutation: $*" >&2
        exit 1
    fi
    [[ $output == *"$1"* ]] || { echo "Unexpected failure: $output" >&2; exit 1; }
    count=$((count + 1))
}
change() {
    cp "$src" "$copy"
    local type=$1
    shift
    fdtput "$type" "$copy" "$@"
    if [[ $1 == / ]]; then reject "$2"; else reject "$1"; fi
}
conf=/wifi_pwm_conf
first=$conf/pwm_channel1_conf
second=$conf/pwm_channel2_conf
pwm=$(fdtget -tu "$src" /pwm@c11086c0 phandle)
# fdtput prepends new nodes: recreate channel 2 intact before channel 1.
cp "$src" "$copy"
fdtput -r "$copy" "$second"
fdtput -c "$copy" "$second"
for key in pwms duty-cycle times; do
    read -ra cells <<<"$(fdtget -tu "$src" "$second" "$key")"
    fdtput -tu "$copy" "$second" "$key" "${cells[@]}"
done
[[ $(fdtget -l "$copy" "$conf") == $'pwm_channel2_conf\npwm_channel1_conf' ]]
reject "$conf" order
change -tu "$first" pwms "$pwm" 0 30542 0
change -tu "$second" pwms "$pwm" 1 30518 0
change -tu "$second" pwms 0 2 30518 0
change -tu "$second" duty-cycle 15260
change -tu "$first" times 7
change -tu /wifi pwm_config 0
change -tu /wifi pinctrl-0 0
change -ts /pinctrl@4b0/wifi_32k_pins/mux groups pwm_f
for key in power_on_pin_level power_on_pin_OD power_init_off power_on_pin2; do
    change -tu /wifi "$key" 0
done
change -tu /bt-dev gpio_en 1
change -tu /bt-dev power_low_level
host=/sdio@d0070000
change -tu "$host" max-frequency 200000000
change -tu "$host" pinctrl-1 0
change -d "$host" non-removable
change -ts "$host/sdio" caps MMC_CAP_4_BIT_DATA
change -tu "$host/sdio" f_max 100000000
change -tu "$host/sdio" gpio_power 1
change -tu "$host" vmmc-supply 1
for node in /firmware/android/fstab /firmware/android/vbmeta /chosen /partitions; do
    cp "$src" "$copy"
    fdtput -cp "$copy" "$node"
    reject "${node##*/}"
done
change -ts / unexpected /dev/block/system
change -ts / unexpected mmcblk0p18
change -ts / unexpected wait,formattable
change -ts /emmc@d0074000 status okay
change -tx /memory@00000000 reg 0 0 0 78000000
change -tx /reserved-memory/linux,meson-fb alloc-ranges 0 78000000 0 800000
change -ts /reserved-memory/linux,secos status okay
change -ts /mtd_nand status okay
printf 'Rejected %d DTB mutations\n' "$count"
