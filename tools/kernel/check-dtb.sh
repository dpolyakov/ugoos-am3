#!/bin/bash
# Lab-only DTB contract; not a boot or recovery test.
set -euo pipefail
blob=${1:?pass an AM3 lab dtb}
check() {
    local actual
    actual=$(fdtget -t "$1" "$blob" "$2" "$3") || { echo "Cannot read: $2 $3" >&2; exit 1; }
    [[ "$actual" = "$4" ]] || { echo "Mismatch: $2 $3 = $actual"; exit 1; }
}
# fdtget -ts flattens string lists: compare NUL separators too.
strings_equal() {
    local node=$1 key=$2 expected
    shift 2
    expected=$(printf '%s\0' "$@" | od -An -v -tu1 | xargs)
    check bu "$node" "$key" "$expected"
}
children() {
    local actual
    actual=$(fdtget -l "$blob" "$1")
    [[ $actual == "$2" ]] || { echo "Unexpected children/order: $1: $actual" >&2; exit 1; }
}
# Fail closed on new power controls, even empty properties or explicit zero.
allow_only() {
    local node=$1 props prop
    shift
    props=$(fdtget -p "$blob" "$node")
    while read -r prop; do
        [[ " $* " == *" $prop "* ]] || { echo "Unexpected: $node $prop" >&2; exit 1; }
    done <<<"$props"
}
handle() {
    local id
    id=$(fdtget -tx "$blob" "$1" phandle) || exit 1
    [[ $id =~ ^[1-9a-f][0-9a-f]{0,7}$ && $id != ffffffff ]] || {
        echo "Invalid phandle: $1" >&2; exit 1;
    }
    printf '%s' "$id"
}

check s / amlogic-dt-id gxm_AM3_2g
check x /memory@00000000 linux,usable-memory '0 100000 0 7ff00000'
allow_only /memory@00000000 device_type linux,usable-memory
check s /emmc@d0074000 status disabled
roots=$(fdtget -l "$blob" /)
if grep -E '^(partitions|chosen)(@|$)' <<<"$roots"; then echo 'Forbidden root node'; exit 1; fi
check s /memory@00000000 device_type memory
check x /reserved-memory/linux,meson-fb alloc-ranges '0 7f800000 0 800000'
check x /reserved-memory/linux,meson-fb size '0 800000'
check x /reserved-memory/linux,secmon alloc-ranges '0 5000000 0 400000'
check x /reserved-memory/linux,secmon size '0 400000'
check s /reserved-memory/linux,secos status disable
check x /reserved-memory/ramoops@0x07400000 reg '0 7400000 0 100000'
check x /ethernet@0xc9410000 internal_phy 0

pins=/pinctrl@4b0
check s "$pins" compatible amlogic,meson-gxl-periphs-pinctrl
check x "$pins/bank@4b0" gpio-controller ''
check x "$pins/bank@4b0" '#gpio-cells' 2
gpio=$(handle "$pins/bank@4b0")
allow_only /wifi compatible dev_name status interrupt_pin irq_trigger_type dhd_static_buf \
    power_on_pin pinctrl-names pinctrl-0 pwm_config
allow_only /bt-dev compatible dev_name status gpio_reset
check s /wifi compatible 'amlogic, aml_wifi'
check s /bt-dev compatible 'amlogic, bt-dev'
check s /wifi status okay
check s /bt-dev status okay
check s /wifi irq_trigger_type GPIO_IRQ_LOW
check x /wifi power_on_pin "$gpio 55 0"
check x /wifi interrupt_pin "$gpio 56 0"
check x /bt-dev gpio_reset "$gpio 60 0"

pin_state() {
    local state=$pins/$3 id
    id=$(handle "$state")
    check x "$1" "$2" "$id"
    children "$state" mux
    check s "$state/mux" function "$4"
    shift 4
    strings_equal "$state/mux" groups "$@"
}
check s /wifi pinctrl-names default
pin_state /wifi pinctrl-0 wifi_32k_pins pwm_e pwm_e
conf=/wifi_pwm_conf
config_id=$(handle "$conf")
check x /wifi pwm_config "$config_id"
children "$conf" $'pwm_channel1_conf\npwm_channel2_conf'
provider=/pwm@c11086c0
check s "$provider" status okay
check s "$provider" compatible amlogic,gx-ee-pwm
check x "$provider" reg '0 c11086c0 0 1c'
check x "$provider" '#pwm-cells' 3
pwm=$(handle "$provider")
channel() {
    local node=$conf/pwm_channel${1}_conf
    check x "$node" pwms "$pwm $2 $(printf '%x' "$3") 0"
    check u "$node" duty-cycle "$4"
    check u "$node" times "$5"
}
channel 1 0 30541 15270 6
channel 2 2 30518 15259 9

host=/sdio@d0070000
slot=$host/sdio
children "$host" sdio
allow_only "$host" status compatible reg interrupts pinctrl-names pinctrl-0 pinctrl-1 \
    clocks clock-names bus-width cap-sd-highspeed cap-mmc-highspeed max-frequency non-removable disable-wp
allow_only "$slot" pinname ocr_avail caps f_min f_max max_req_size card_type
check s "$host" status okay
check s "$host" compatible 'amlogic, meson-mmc-gxm'
check x "$host" reg '0 d0070000 0 2000'
check u "$host" bus-width 4
check u "$host" max-frequency 100000000
for flag in cap-sd-highspeed cap-mmc-highspeed non-removable disable-wp; do
    check x "$host" "$flag" ''
done
strings_equal "$host" pinctrl-names sdio_clk_cmd_pins sdio_all_pins
pin_state "$host" pinctrl-0 sdio_clk_cmd_pins sdio sdio_clk sdio_cmd
pin_state "$host" pinctrl-1 sdio_all_pins sdio sdio_d{0..3} sdio_clk sdio_cmd
for state in sdio_clk_cmd_pins sdio_all_pins; do
    check x "$pins/$state/mux" input-enable ''
    check x "$pins/$state/mux" bias-pull-up ''
done
check s "$slot" pinname sdio
check x "$slot" card_type 3
check x "$slot" ocr_avail 200080
check u "$slot" f_min 400000
check u "$slot" f_max 200000000
check x "$slot" max_req_size 20000
strings_equal "$slot" caps MMC_CAP_4_BIT_DATA MMC_CAP_MMC_HIGHSPEED MMC_CAP_SD_HIGHSPEED \
    MMC_CAP_NONREMOVABLE MMC_CAP_UHS_SDR12 MMC_CAP_UHS_SDR25 MMC_CAP_UHS_SDR50 \
    MMC_CAP_UHS_SDR104 MMC_PM_KEEP_POWER MMC_CAP_SDIO_IRQ

# No donor Android partition policy in this offline hardware description.
check s /mtd_nand status disabled
tree=$(dtc -q -I dtb -O dts "$blob")
if grep -E 'fstab|vbmeta|/dev/block|mmcblk|formattable|bootargs|by_name_prefix' <<<"$tree"; then
    echo 'Forbidden storage or boot policy in lab DTB' >&2
    exit 1
fi
children /firmware ''
printf 'AM3 lab DTB: static checks passed; no donor Android mounts; NOT for boot\n'
