"""clean_text 参数化测试：零宽字符、不间断空格、BOM、换行、超长截断。"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cleaning import TEXT_TRUNCATED, clean_text  # noqa: E402


def test_zero_width_chars_removed():
    result = clean_text("会\u200b员\u200c名\u200d称")
    assert result.value == "会员名称"
    assert result.warnings == []


def test_nbsp_and_bom_removed():
    result = clean_text("﻿会员 名称 ")
    assert result.value == "会员 名称"


def test_single_line_field_drops_newlines():
    result = clean_text("第一行\n第二行\r\n第三行")
    assert result.value == "第一行第二行第三行"
    assert "\n" not in result.value


def test_whitespace_collapsed_and_stripped():
    result = clean_text("  会员   名称  ")
    assert result.value == "会员 名称"


def test_overlong_truncated_with_warning():
    result = clean_text("会" * 10, max_len=6)
    assert result.value == "会" * 6
    assert TEXT_TRUNCATED in result.warnings


def test_none_returns_none():
    result = clean_text(None)
    assert result.value is None


def test_non_string_coerced():
    result = clean_text(123)
    assert result.value == "123"


def test_exact_max_len_no_warning():
    result = clean_text("会员", max_len=2)
    assert result.value == "会员"
    assert result.warnings == []
