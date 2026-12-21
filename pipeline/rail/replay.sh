#!/usr/bin/env bash
# Run only inside a freshly extracted engineering pack.
set -eu
test -n "${ATLAS:-}" || { echo "Set ATLAS to the quarter atlas SQLite path"; exit 2; }
test -f "$ATLAS"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 R0.py
python3 C2.py
python3 W1.py
python3 platform_layer.py R0 C2 W1
python3 qa.py
python3 links.py
python3 gauge.py
