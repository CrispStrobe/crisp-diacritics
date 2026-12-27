#!/usr/bin/env bash
# Run from the repository root. Emscripten 6.0.2 for the optional web target.
set -euo pipefail
out=${1:-build/arud}
mkdir -p "$out"
python3 arud/tables.py >"$out/patterns.inc"
"${CXX:-c++}" -std=c++17 -Wall -Wextra -O2 -I"$out" arud/scan.cpp -o "$out/crisp-arud"
if [[ ${2:-} == web ]]; then
    em++ -std=c++17 -Wno-deprecated-declarations -Os -I"$out" arud/scan.cpp \
      --no-entry -sENVIRONMENT=web -sMODULARIZE=1 -sEXPORT_ES6=1 -sDYNAMIC_EXECUTION=0 \
      -sEXPORTED_FUNCTIONS=_arud_scan -sEXPORTED_RUNTIME_METHODS=ccall \
      -o "$out/scan.mjs"
fi
