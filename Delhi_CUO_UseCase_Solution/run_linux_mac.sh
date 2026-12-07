#!/usr/bin/env bash
# Linux / macOS launcher (equivalent of RUN_SOLUTION.bat)
set -e
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
[ -x .venv/bin/python ] || $PY -m venv .venv
.venv/bin/python -c "import numpy, pandas, shapely, openpyxl" 2>/dev/null || .venv/bin/python -m pip install -r requirements.txt
.venv/bin/python src/run_all.py "$@"
