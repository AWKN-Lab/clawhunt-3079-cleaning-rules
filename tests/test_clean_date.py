"""clean_date 参数化测试：格式、Excel 序列号、年月精度、两位年份、无效与超范围。"""

import sys
from datetime import date, datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cleaning import (  # noqa: E402
    DATE_AMBIGUOUS,
    DATE_INVALID,
    DATE_OUT_OF_RANGE,
    clean_date,
)

TODAY = date(2026, 11, 27)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("2026-03-15", date(2026, 3, 15)),
        ("2026/03/15", date(2026, 3, 15)),
        ("2026.03.15", date(2026, 3, 15)),
        ("2026年3月15日", date(2026, 3, 15)),
        ("20260315", date(2026, 3, 15)),
        ("2026-3-5", date(2026, 3, 5)),
        ("2026年12月31日", date(2026, 12, 31)),
        (date(2026, 3, 15), date(2026, 3, 15)),
    ],
)
def test_date_formats(raw, expected):
    result = clean_date(raw, today=TODAY)
    assert result.errors == []
    assert result.value == expected
    assert result.precision == "day"


@pytest.mark.parametrize(
    "serial,expected",
    [
        (1, date(1900, 1, 1)),
        (59, date(1900, 2, 28)),
        (61, date(1900, 3, 1)),
        (44927, date(2023, 1, 1)),
        (45658, date(2025, 1, 1)),
        (45988, date(2025, 11, 27)),
        ("44927", date(2023, 1, 1)),
    ],
)
def test_excel_serial_matches_excel_display(serial, expected):
    """Excel 序列号转换结果与 Excel 显示的日期一致（含 1900-03-01 之后的值）。"""
    result = clean_date(serial, today=TODAY)
    assert result.errors == []
    assert result.value == expected


def test_excel_serial_60_is_phantom_feb_29():
    # Excel 把不存在的 1900-02-29 当作第 60 天：历史缺陷，记无效日期。
    result = clean_date(60, today=TODAY)
    assert result.value is None
    assert DATE_INVALID in result.errors


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("2026-03", date(2026, 3, 1)),
        ("2026/03", date(2026, 3, 1)),
        ("2026年3月", date(2026, 3, 1)),
    ],
)
def test_year_month_only_takes_first_day(raw, expected):
    result = clean_date(raw, today=TODAY)
    assert result.errors == []
    assert result.value == expected
    assert result.precision == "month"


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("26-03-15", date(2026, 3, 15)),
        ("99-01-01", date(1999, 1, 1)),
    ],
)
def test_two_digit_year_warns_ambiguous(raw, expected):
    result = clean_date(raw, today=TODAY)
    assert result.value == expected
    assert DATE_AMBIGUOUS in result.warnings


@pytest.mark.parametrize("raw", ["2026-02-30", "2026-13-01", "20260230", "not a date", "", "2026-03-15x"])
def test_invalid_dates(raw):
    result = clean_date(raw, today=TODAY)
    assert result.value is None
    assert DATE_INVALID in result.errors


@pytest.mark.parametrize("raw", ["1999-06-01", "2035-01-01"])
def test_out_of_range_warns(raw):
    result = clean_date(raw, today=TODAY)
    assert DATE_OUT_OF_RANGE in result.warnings
    assert result.value is not None


def test_date_with_time_parsed_in_shanghai():
    result = clean_date("2026-03-15 14:30:00", today=TODAY)
    assert result.errors == []
    assert result.value == date(2026, 3, 15)
    assert result.precision == "datetime"


def test_datetime_input_keeps_date():
    result = clean_date(datetime(2026, 3, 15, 9, 0), today=TODAY)
    assert result.errors == []
    assert result.value == date(2026, 3, 15)
    assert result.precision == "datetime"


def test_none_is_invalid():
    result = clean_date(None, today=TODAY)
    assert result.value is None
    assert DATE_INVALID in result.errors
