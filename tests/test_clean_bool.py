"""clean_bool 参数化测试：是/否、Y/N、√/×、有/无、1/0。"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cleaning import BOOL_UNKNOWN, clean_bool  # noqa: E402


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("是", True),
        ("Y", True),
        ("y", True),
        ("yes", True),
        ("√", True),
        ("有", True),
        ("1", True),
        (1, True),
        (True, True),
        ("否", False),
        ("N", False),
        ("n", False),
        ("no", False),
        ("×", False),
        ("无", False),
        ("0", False),
        (0, False),
        (False, False),
    ],
)
def test_bool_synonyms(raw, expected):
    result = clean_bool(raw)
    assert result.errors == []
    assert result.warnings == []
    assert result.value is expected


@pytest.mark.parametrize("raw", [None, "", "   "])
def test_blank_bool_returns_none(raw):
    result = clean_bool(raw)
    assert result.value is None
    assert result.errors == []
    assert result.warnings == []


@pytest.mark.parametrize("raw", ["maybe", "2", "对"])
def test_unknown_bool_warns(raw):
    result = clean_bool(raw)
    assert result.value is None
    assert BOOL_UNKNOWN in result.warnings
