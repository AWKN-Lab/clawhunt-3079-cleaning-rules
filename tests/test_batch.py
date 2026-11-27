"""clean_batch 参数化测试：批次级未知枚举值汇总（带出现次数）。"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cleaning import clean_batch, load_default_tables, load_synonym_table  # noqa: E402

CONFIG_DIR = Path(__file__).resolve().parents[1] / "config" / "synonyms"


@pytest.fixture(scope="module")
def tables():
    return load_default_tables(CONFIG_DIR)


def test_unknown_enum_counts_in_batch_summary(tables):
    rows = [
        {"member_date": "2026-03-15", "amount_text": "¥1,234.56", "status": "在用", "is_active": "是", "note": "正常"},
        {"member_date": "2026-03-16", "amount_text": "2万", "status": "待定", "is_active": "否", "note": "待定"},
        {"member_date": "2026-03-17", "amount_text": "100元", "status": "待定", "is_active": "Y", "note": "待定"},
        {"member_date": "2026-03-18", "amount_text": "50", "status": "其他", "is_active": "N", "note": "其他"},
        {"member_date": "2026-03-19", "amount_text": "10", "status": "正常", "is_active": "√", "note": "正常"},
    ]
    cleaned, summary = clean_batch(rows, tables)
    assert summary.total_rows == 5
    assert summary.unknown_enum == {"status": {"待定": 2, "其他": 1}}
    assert cleaned[0]["status"].value == "active"
    assert cleaned[0]["amount_fen"].value == 123456
    assert cleaned[1]["amount_fen"].value == 2000000


def test_batch_without_unknown_has_empty_summary(tables):
    rows = [
        {"member_date": "2026-03-15", "amount_text": "100", "status": "在用", "is_active": "是", "note": "x"},
    ]
    _, summary = clean_batch(rows, tables)
    assert summary.unknown_enum == {}
    assert summary.rows_with_warnings == 0
    assert summary.rows_with_errors == 0


def test_batch_counts_warning_and_error_rows(tables):
    rows = [
        {"member_date": "2026-02-30", "amount_text": "100", "status": "在用", "is_active": "是", "note": "x"},
        {"member_date": "2026-03-15", "amount_text": "100", "status": "待定", "is_active": "是", "note": "x"},
    ]
    _, summary = clean_batch(rows, tables)
    assert summary.rows_with_errors == 1
    assert summary.rows_with_warnings == 1


def test_load_default_tables_keys(tables):
    assert set(tables) == {"status"}
    assert "active" in tables["status"]


def test_empty_batch(tables):
    _, summary = clean_batch([], tables)
    assert summary.total_rows == 0
    assert summary.unknown_enum == {}
