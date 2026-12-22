#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $# == 1 && -n $1 && -d $1/.repo && -f $1/build/make/core/Makefile ]] || {
    echo 'invalid Android root: expected disposable repo sync' >&2; exit 1;
}
python3 scripts/preflight.py --donor "$1"
python3 scripts/stage_am3.py "$1"
python3 scripts/stage_vendor.py "$1"
