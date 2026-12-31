#!/bin/bash
set -eu -o pipefail
cd "$(dirname "$0")/.."
if ! command -v python3 >/dev/null; then
    echo 'FAIL install Python 3.10+' >&2
    exit 1
fi
exec python3 scripts/doctor.py
