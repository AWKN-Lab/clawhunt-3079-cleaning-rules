#!/usr/bin/env bash
# #3079 最小样品一键自测（setup.sh）
# 1/4 建 venv 并安装依赖；2/4 跑 pytest；3/4 跑变异自证；4/4 核对 MANIFEST。
# 任何一步失败都退出非零，绝不跳过自测。
set -uo pipefail
cd "$(dirname "$0")"

CANDIDATES=".venv/bin/python python3.12 python3.11 python3 python"

exists() { [ -x "$1" ] || command -v "$1" >/dev/null 2>&1; }

pick_py() {
  for c in $CANDIDATES; do
    if exists "$c"; then
      if "$c" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" 2>/dev/null; then
        echo "$c"
        return 0
      fi
    fi
  done
  return 1
}

pick_test_py() {
  for c in $CANDIDATES; do
    if exists "$c"; then
      if "$c" -c "import pytest, yaml" 2>/dev/null; then
        echo "$c"
        return 0
      fi
    fi
  done
  return 1
}

PY="$(pick_py)" || { echo "ERROR: 未找到 Python >= 3.11 的解释器" >&2; exit 1; }
echo "PY=$PY ($("$PY" --version 2>&1))"

TEST_PY="$(pick_test_py)" || {
  echo "未找到能 import pytest 与 yaml 的解释器，尝试建本地 venv 并安装依赖..."
  "$PY" -m venv .venv || { echo "ERROR: 创建 venv 失败；不要跳过自测。" >&2; exit 1; }
  ./.venv/bin/pip install -r requirements.txt || { echo "ERROR: 安装依赖失败；不要跳过自测。" >&2; exit 1; }
  TEST_PY="$(pick_test_py)" || {
    echo "ERROR: 安装后仍未找到能 import pytest 与 yaml 的解释器；不要跳过自测。" >&2
    exit 1
  }
}
echo "TEST_PY=$TEST_PY ($("$TEST_PY" -c "import pytest, yaml; print('pytest', pytest.__version__, 'yaml', yaml.__version__)" 2>&1))"

echo "=== 1/3 自测 pytest ==="
"$TEST_PY" -m pytest -q | tee evidence/pytest.log || { echo "ERROR: pytest 未通过" >&2; exit 1; }

echo "=== 2/3 变异自证 ==="
"$TEST_PY" scripts/mutation_check.py | tee evidence/mutation_proof.log || { echo "ERROR: 变异自证未通过" >&2; exit 1; }

echo "=== 3/3 核对 MANIFEST ==="
sha256sum -c MANIFEST.md || { echo "ERROR: MANIFEST 核对失败" >&2; exit 1; }

echo "SELFTEST: PASS"
exit 0
