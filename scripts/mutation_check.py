"""变异自证：改坏三处关键逻辑，测试必须变红；改完逐字节恢复并核对 SHA。

M1：Excel 序列号基准日 1899-12-30 改为 1899-12-31 → 日期测试变红。
M2：金额「万」乘数 10000 改为 1 → 金额测试变红。
M3：批次未知枚举汇总计数改为空字典 → 批次测试变红。
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "src" / "cleaning" / "cleaning.py"
BATCH = ROOT / "src" / "cleaning" / "batch.py"

MUTATIONS = [
    (
        "M1",
        TARGET,
        "date(1899, 12, 30)",
        "date(1899, 12, 31)",
        ["tests/test_clean_date.py::test_excel_serial_matches_excel_display"],
    ),
    (
        "M2",
        BATCH,
        None,
        None,
        ["tests/test_clean_amount.py"],
    ),
    (
        "M3",
        BATCH,
        'summary.unknown_enum = {\n        field_name: dict(counter)',
        'summary.unknown_enum = {\n        field_name: {}',
        ["tests/test_batch.py::test_unknown_enum_counts_in_batch_summary"],
    ),
]

M2_OLD = "amount = amount * Decimal(10000)"
M2_NEW = "amount = amount * Decimal(1)"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_pytest(args: list[str]) -> subprocess.CompletedProcess:
    env = {"PYTHONPATH": str(ROOT / "src"), "PATH": "/usr/bin:/bin"}
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", *args],
        cwd=ROOT,
        env={**env, "PYTHONPATH": str(ROOT / "src")},
        capture_output=True,
        text=True,
        timeout=300,
    )


def main() -> int:
    original = {p: (p.read_bytes(), sha(p)) for p in (TARGET, BATCH)}
    failures = []
    try:
        for name, path, old, new, tests in MUTATIONS:
            if name == "M2":
                old, new, path = M2_OLD, M2_NEW, TARGET
            text = path.read_text(encoding="utf-8")
            assert old in text, f"{name}: 未找到变异锚点 {old!r}"
            path.write_text(text.replace(old, new, 1), encoding="utf-8")
            proc = run_pytest(tests)
            tail = (proc.stdout + proc.stderr).strip().splitlines()[-1] if (proc.stdout + proc.stderr).strip() else ""
            print(f"{name}: exit={proc.returncode} :: {tail}")
            if proc.returncode == 0:
                failures.append(f"{name}: 变异后测试仍全过，自证失败")
            path.write_bytes(original[path][0])
            assert sha(path) == original[path][1], f"{name}: 恢复后 SHA 不一致"
            print(f"{name}: 已恢复，SHA 与变异前一致")
    finally:
        for path, (data, digest) in original.items():
            if sha(path) != digest:
                path.write_bytes(data)
    if failures:
        print("MUTATION CHECK: FAIL")
        for item in failures:
            print(" - " + item)
        return 1
    print("MUTATION CHECK: PASS (3/3 变异均被测试捕获，源码已恢复原样)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
