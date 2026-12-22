#!/bin/bash
# Input: modprobe --show-modversions output. Never insert modules.
set -euo pipefail
awk '
    FILENAME != "-" { crc[$2] = tolower($1); next }
    NF != 2 || !($2 in crc) || crc[$2] != tolower($1) {
        print "Unknown symbol or CRC mismatch:", $2 > "/dev/stderr"; bad++; next
    }
    { matched++; if ($2 == "module_layout") layout=1 }
    END { print matched+0, "matched;", bad+0, "invalid"; exit (bad || !layout || matched < 2) }
' "${1:?Module.symvers required}" -