#!/bin/bash
# Lab-only DTB contract; not a boot or recovery test.
set -euo pipefail
blob=${1:?pass an AM3 lab dtb}
check() {
    local actual
    actual=$(fdtget -t "$1" "$blob" "$2" "$3")
    [[ "$actual" = "$4" ]] || { echo "Mismatch: $2 $3 = $actual"; exit 1; }
}
check s / amlogic-dt-id gxm_AM3_2g
check x /memory@00000000 linux,usable-memory '0 100000 0 7ff00000'
check s /emmc@d0074000 status disabled
if fdtget -l "$blob" / | grep -Fx partitions; then exit 1; fi
check x /ethernet@0xc9410000 internal_phy 0
check s /sdio@d0070000 status okay
check x /sdio@d0070000/sdio card_type 3
check x /sdio@d0070000/sdio ocr_avail 200080
check s /wifi irq_trigger_type GPIO_IRQ_LOW
gpio=$(fdtget -tx "$blob" /wifi power_on_pin | cut -d' ' -f1)
check x /wifi power_on_pin "$gpio 55 0"
check x /wifi interrupt_pin "$gpio 56 0"
check x /bt-dev gpio_reset "$gpio 60 0"
check x /wifi_pwm_conf/pwm_channel1_conf times 6
check x /wifi_pwm_conf/pwm_channel2_conf times 9
printf 'AM3 lab DTB: static checks passed; NOT for boot\n'
