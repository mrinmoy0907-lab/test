#!/usr/bin/env bash
# Linux / macOS launcher (equivalent of run.bat). "./run_linux_mac.sh view" only serves the dashboard.
set -e
cd "$(dirname "$0")"
PY=${DL_PYTHON:-python3}
[ -x .venv/bin/python ] || $PY -m venv .venv
if ! cmp -s requirements.txt .venv/dl_requirements.txt; then
  if ls wheels/*.whl >/dev/null 2>&1; then .venv/bin/python -m pip install --no-index --find-links wheels -r requirements.txt
  else .venv/bin/python -m pip install -r requirements.txt; fi
  cp requirements.txt .venv/dl_requirements.txt
fi
[ "$1" = "view" ] || .venv/bin/python src/run_all.py --no-browser
.venv/bin/python src/serve.py 8050
