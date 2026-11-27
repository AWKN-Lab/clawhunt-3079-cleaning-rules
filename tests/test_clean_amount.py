"""clean_amount_fen 参数化测试：单位、千分位、全角、括号负数、空白、区间、舍入。"""

import sys
from decimal import Decimal
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cleaning import AMOUNT_INVALID, AMOUNT_RANGE, clean_amount_fen  # noqa: E402


@pytest.mark.parametrize(
    "raw,expected_fen",
    [
        ("¥1,234.56", 123456),
        ("1234.56元", 123456),
        ("1.5万元", 1500000),
        ("2万", 2000000),
        ("1,234,567.89", 123456789),
        ("１２３４.５６", 123456),
        ("(¥1,234.56)", -123456),
        ("-50", -5000),
        ("0", 0),
        ("0.005", 1),  # 0.5 分按四舍五入进 1 分
        ("100", 10000),
        ("￥9,999.99", 999999),
        ("3.45万", 3450000),
    ],
)
def test_amount_text_to_fen(raw, expected_fen):
    result = clean_amount_fen(raw)
    assert result.errors == []
    assert result.value == expected_fen
    assert isinstance(result.value, int)


@pytest.mark.parametrize(
    "raw,expected_fen",
    [
        (100, 10000),
        (Decimal("12.34"), 1234),
        (Decimal("0.01"), 1),
    ],
)
def test_numeric_input_is_yuan(raw, expected_fen):
    result = clean_amount_fen(raw)
    assert result.errors == []
    assert result.value == expected_fen


@pytest.mark.parametrize("raw", ["   ", "", None])
def test_blank_returns_none_not_zero(raw):
    result = clean_amount_fen(raw)
    assert result.errors == []
    assert result.value is None


@pytest.mark.parametrize("raw", ["100-200", "100~200", "100～200", "1万-2万"])
def test_range_notation_is_error(raw):
    result = clean_amount_fen(raw)
    assert result.value is None
    assert AMOUNT_RANGE in result.errors


@pytest.mark.parametrize("raw", ["abc", "1,23", "12.34.56", "一千元"])
def test_unparseable_is_error(raw):
    result = clean_amount_fen(raw)
    assert result.value is None
    assert AMOUNT_INVALID in result.errors
