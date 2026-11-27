#!/usr/bin/env bash
# 一键复跑：bash scripts/run_all.sh（与 setup.sh 同口径，不建 venv，用当前 pytest）
set -uo pipefail
cd "$(dirname "$0")/.."
PY="${TEST_PY:-python3}"
echo "PY=$PY"
"$PY" -m pytest -q | tee evidence/pytest.log
"$PY" scripts/mutation_check.py | tee evidence/mutation_proof.log
"$PY" scripts/verify_no_float.py | tee evidence/no_float.log
sha256sum -c MANIFEST.md
echo "RUN_ALL: PASS"
