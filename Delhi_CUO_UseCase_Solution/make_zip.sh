#!/usr/bin/env bash
# Builds dist/Delhi_CUO_UseCase_Solution.zip (with pre-computed results)
set -e
cd "$(dirname "$0")/.."
mkdir -p dist
rm -f dist/Delhi_CUO_UseCase_Solution.zip
zip -rq dist/Delhi_CUO_UseCase_Solution.zip Delhi_CUO_UseCase_Solution \
  -x "*/.venv/*" "*/__pycache__/*" "*.pyc" "*/make_zip.sh"
ls -lh dist/Delhi_CUO_UseCase_Solution.zip
