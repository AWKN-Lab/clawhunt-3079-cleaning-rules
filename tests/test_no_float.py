"""AC3 的代码检索部分：实现代码（src/）中不出现二进制浮点运算。

检索口径：对 src/ 下全部 .py 文件做源码扫描，禁止出现 float 类型名
（float(、float 标注、float 字面调用）。金额运算只用 Decimal。
测试文件本身不在扫描范围内。
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
_FLOAT_TOKEN = re.compile(r"\bfloat\b")


def test_no_float_token_in_source():
    hits = []
    for path in sorted(SRC_DIR.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for lineno, line in enumerate(text.splitlines(), start=1):
            if _FLOAT_TOKEN.search(line):
                hits.append(f"{path.relative_to(SRC_DIR)}:{lineno}: {line.strip()}")
    assert hits == [], "src/ 中出现 float 相关代码：\n" + "\n".join(hits)


def test_amount_results_are_int_not_float():
    from decimal import Decimal

    from cleaning import clean_amount_fen

    for raw in ["¥1,234.56", "1.5万元", "0.005", "(¥100.00)"]:
        result = clean_amount_fen(raw)
        assert isinstance(result.value, int), raw
        assert not isinstance(result.value, Decimal)
