"""clean_enum 参数化测试：同义词表（YAML）映射与未知值。"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cleaning import ENUM_UNKNOWN, clean_enum, load_synonym_table  # noqa: E402

TABLE_PATH = Path(__file__).resolve().parents[1] / "config" / "synonyms" / "status.yaml"


@pytest.fixture(scope="module")
def table():
    return load_synonym_table(TABLE_PATH)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("在用", "active"),
        ("正常", "active"),
        ("有效", "active"),
        ("ACTIVE", "active"),
        ("Active", "active"),
        ("active", "active"),
        ("暂停", "suspended"),
        ("冻结", "suspended"),
        ("流失", "churned"),
        ("注销", "churned"),
    ],
)
def test_synonyms_map_to_canonical(table, raw, expected):
    result = clean_enum(raw, table)
    assert result.errors == []
    assert result.warnings == []
    assert result.value == expected


def test_unknown_value_warns_and_keeps_original(table):
    result = clean_enum("待定", table)
    assert result.value == "待定"
    assert ENUM_UNKNOWN in result.warnings


def test_empty_value_is_error(table):
    result = clean_enum("   ", table)
    assert ENUM_UNKNOWN in result.errors


def test_table_loads_three_canonical_values(table):
    assert set(table) == {"active", "suspended", "churned"}
    assert len(table["active"]) == 6
