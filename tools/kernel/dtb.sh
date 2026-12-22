#!/bin/bash
set -euo pipefail
cd /work/linux
cpp -nostdinc -I include -I arch/arm64/boot/dts/amlogic -undef -D__DTS__ -x assembler-with-cpp /tools/am3-lab.dts |
    dtc -q -I dts -O dtb -o /work/am3-lab.dtb
bash /tools/test-check-dtb.sh /work/am3-lab.dtb
