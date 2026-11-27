"""通用清洗器：日期、金额转分、枚举同义词、布尔值、文本。

本模块只用标准库 + Decimal 做金额运算；金额计算全程 Decimal，
不使用二进制浮点运算。
只用虚构测试数据，不含任何真实个人信息或企业信息。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

SHANGHAI = ZoneInfo("Asia/Shanghai")

# 问题代码（与 README 的问题代码表一致）
DATE_AMBIGUOUS = "DATE_AMBIGUOUS"
DATE_INVALID = "DATE_INVALID"
DATE_OUT_OF_RANGE = "DATE_OUT_OF_RANGE"
AMOUNT_RANGE = "AMOUNT_RANGE"
AMOUNT_INVALID = "AMOUNT_INVALID"
ENUM_UNKNOWN = "ENUM_UNKNOWN"
BOOL_UNKNOWN = "BOOL_UNKNOWN"
TEXT_TRUNCATED = "TEXT_TRUNCATED"

_FULLWIDTH_DIGITS = str.maketrans("０１２３４５６７８９，．", "0123456789,.")
_ZERO_WIDTH = ("​", "‌", "‍", "﻿", "⁠")
_EXCEL_EPOCH = date(1899, 12, 30)  # 序列号 1 = 1900-01-01，且已含 1900-02-29 缺陷修正
_EXCEL_MAX_SERIAL = 2958465  # 9999-12-31


@dataclass
class CleanResult:
    """单字段清洗结果。value 为清洗后的值；warnings / errors 装问题代码。"""

    value: Any = None
    precision: str = "day"
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def _warn(result: CleanResult, code: str) -> None:
    if code not in result.warnings:
        result.warnings.append(code)


def _out_of_range(d: date, today: date) -> bool:
    if d < date(2000, 1, 1):
        return True
    try:
        limit = date(today.year + 5, today.month, today.day)
    except ValueError:  # 2 月 29 日的年份进位
        limit = date(today.year + 5, today.month, 28)
    return d > limit


def _check_range(result: CleanResult, d: date, today: date) -> None:
    if _out_of_range(d, today):
        _warn(result, DATE_OUT_OF_RANGE)


def _pivot_year(yy: int) -> int:
    return 2000 + yy if yy <= 69 else 1900 + yy


def clean_date(value: Any, today: date | None = None) -> CleanResult:
    """清洗日期。

    支持：年-月-日、年/月/日、年.月.日、X年X月X日、8 位紧凑数字、
    Excel 1900 日期序列号（含 1900-02-29 历史缺陷处理）、只有年月
    （取当月 1 日，precision=month）、两位年份（记 warning
    DATE_AMBIGUOUS）。含时间的按 Asia/Shanghai 时区解析。
    不存在的日期记 error DATE_INVALID；早于 2000 年或晚于当前日期
    5 年记 warning DATE_OUT_OF_RANGE。
    """
    result = CleanResult()
    ref = today or date.today()
    if value is None or (isinstance(value, str) and not value.strip()):
        result.errors.append(DATE_INVALID)
        return result
    if isinstance(value, datetime):
        dt = value if value.tzinfo is not None else value.replace(tzinfo=SHANGHAI)
        result.value = dt.date()
        result.precision = "datetime"
        _check_range(result, result.value, ref)
        return result
    if isinstance(value, date):
        result.value = value
        _check_range(result, value, ref)
        return result
    if isinstance(value, int) and not isinstance(value, bool):
        return _clean_excel_serial(value, ref)
    if isinstance(value, str):
        text = value.strip()
        if text.isdigit():
            if len(text) == 8:
                return _clean_compact(text, ref)
            if len(text) <= 6:
                return _clean_excel_serial(int(text), ref)
            result.errors.append(DATE_INVALID)
            return result
        return _clean_date_text(text, ref)
    result.errors.append(DATE_INVALID)
    return result


def _clean_excel_serial(serial: int, ref: date) -> CleanResult:
    result = CleanResult()
    if serial < 1 or serial > _EXCEL_MAX_SERIAL:
        result.errors.append(DATE_INVALID)
        return result
    if serial == 60:
        # Excel 把不存在的 1900-02-29 当作第 60 天：历史缺陷，记为无效日期。
        result.errors.append(DATE_INVALID)
        return result
    if serial < 60:
        # 缺陷尚未发生：序列号 1 = 1900-01-01。
        result.value = date(1899, 12, 31) + timedelta(days=serial)
    else:
        # 序列号 61 起按含缺陷的基准换算：61 = 1900-03-01。
        result.value = _EXCEL_EPOCH + timedelta(days=serial)
    _check_range(result, result.value, ref)
    return result


def _clean_compact(text: str, ref: date) -> CleanResult:
    result = CleanResult()
    try:
        d = date(int(text[0:4]), int(text[4:6]), int(text[6:8]))
    except ValueError:
        result.errors.append(DATE_INVALID)
        return result
    result.value = d
    _check_range(result, d, ref)
    return result


_DATE_PATTERNS = [
    # (正则, 年月日分组顺序, 是否两位年份)
    (re.compile(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}))?)?$"), False),
    (re.compile(r"^(\d{4})年(\d{1,2})月(\d{1,2})日(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}))?)?$"), False),
    (re.compile(r"^(\d{2})[-/.](\d{1,2})[-/.](\d{1,2})$"), True),
    (re.compile(r"^(\d{4})[-/.](\d{1,2})$"), "month"),
    (re.compile(r"^(\d{4})年(\d{1,2})月$"), "month"),
]


def _clean_date_text(text: str, ref: date) -> CleanResult:
    result = CleanResult()
    for pattern, kind in _DATE_PATTERNS:
        m = pattern.match(text)
        if not m:
            continue
        groups = m.groups()
        if kind == "month":
            year, month = int(groups[0]), int(groups[1])
            try:
                d = date(year, month, 1)
            except ValueError:
                result.errors.append(DATE_INVALID)
                return result
            result.value = d
            result.precision = "month"
            _check_range(result, d, ref)
            return result
        year = _pivot_year(int(groups[0])) if kind is True else int(groups[0])
        if kind is True:
            _warn(result, DATE_AMBIGUOUS)
        try:
            d = date(year, int(groups[1]), int(groups[2]))
        except ValueError:
            result.errors.append(DATE_INVALID)
            return result
        result.value = d
        if len(groups) > 3 and groups[3] is not None:
            result.precision = "datetime"
        _check_range(result, d, ref)
        return result
    result.errors.append(DATE_INVALID)
    return result


_AMOUNT_RANGE_RE = re.compile(r"^\s*.+?\s*[-~～–—]\s*.+?\s*$")
_NUMBER_RE = re.compile(r"^[+-]?(\d{1,3}(,\d{3})*|\d+)(\.\d+)?$")


def clean_amount_fen(value: Any) -> CleanResult:
    """金额文本转整数分，全程 Decimal，按四舍五入取整。

    支持：¥ / 元 / 万元 / 万单位、千分位逗号、全角数字、括号表示负数。
    空白返回 None（与 0 区分）；区间写法记 error AMOUNT_RANGE；
    无法解析记 error AMOUNT_INVALID。
    """
    result = CleanResult()
    if value is None:
        return result
    if isinstance(value, bool):
        result.errors.append(AMOUNT_INVALID)
        return result
    if isinstance(value, Decimal):
        result.value = int((value * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        return result
    if isinstance(value, int):
        result.value = value * 100
        return result
    if not isinstance(value, str):
        result.errors.append(AMOUNT_INVALID)
        return result
    text = value.strip().translate(_FULLWIDTH_DIGITS).replace(" ", " ").strip()
    if not text:
        return result  # 空白返回 None，与 0 区分
    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative = True
        text = text[1:-1].strip()
    text = text.replace("¥", "").replace("￥", "").replace("元", "").strip()
    wan = False
    if text.endswith("万元"):
        wan = True
        text = text[:-2]
    elif text.endswith("万"):
        wan = True
        text = text[:-1]
    text = text.strip()
    if _AMOUNT_RANGE_RE.match(text) and not _NUMBER_RE.match(text):
        result.errors.append(AMOUNT_RANGE)
        return result
    if not _NUMBER_RE.match(text):
        result.errors.append(AMOUNT_INVALID)
        return result
    amount = Decimal(text.replace(",", ""))
    if wan:
        amount = amount * Decimal(10000)
    fen = (amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    result.value = -int(fen) if negative else int(fen)
    return result


def load_synonym_table(path: str | Path) -> dict[str, list[str]]:
    """从 YAML 同义词表文件加载：{标准值: [同义词, ...]}。"""
    import yaml

    with open(path, encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    table: dict[str, list[str]] = {}
    for canonical, synonyms in data.items():
        items = synonyms if isinstance(synonyms, list) else [synonyms]
        table[str(canonical)] = [str(item) for item in items]
    return table


def _normalize(text: str) -> str:
    return text.strip().casefold()


def clean_enum(value: Any, table: dict[str, list[str]]) -> CleanResult:
    """枚举同义词清洗：每个字段一张同义词表，未知值记 warning ENUM_UNKNOWN。"""
    result = CleanResult()
    if value is None or (isinstance(value, str) and not value.strip()):
        result.errors.append(ENUM_UNKNOWN)
        return result
    text = value if isinstance(value, str) else str(value)
    norm = _normalize(text)
    lookup: dict[str, str] = {}
    for canonical, synonyms in table.items():
        lookup[_normalize(canonical)] = canonical
        for synonym in synonyms:
            lookup[_normalize(synonym)] = canonical
    if norm in lookup:
        result.value = lookup[norm]
        return result
    result.value = text.strip()
    _warn(result, ENUM_UNKNOWN)
    return result


_BOOL_TRUE = {"是", "y", "yes", "true", "√", "有", "1"}
_BOOL_FALSE = {"否", "n", "no", "false", "×", "无", "0"}


def clean_bool(value: Any) -> CleanResult:
    """布尔值清洗：支持 是/否、Y/N、√/×、有/无、1/0。"""
    result = CleanResult()
    if value is None or (isinstance(value, str) and not value.strip()):
        return result
    if isinstance(value, bool):
        result.value = value
        return result
    if isinstance(value, int):
        if value == 1:
            result.value = True
            return result
        if value == 0:
            result.value = False
            return result
        _warn(result, BOOL_UNKNOWN)
        return result
    if isinstance(value, str):
        norm = _normalize(value)
        if norm in _BOOL_TRUE:
            result.value = True
            return result
        if norm in _BOOL_FALSE:
            result.value = False
            return result
        _warn(result, BOOL_UNKNOWN)
        return result
    _warn(result, BOOL_UNKNOWN)
    return result


def clean_text(value: Any, max_len: int = 200) -> CleanResult:
    """文本清洗：去零宽字符、不间断空格、BOM；单行字段去换行；超长截断并记 warning TEXT_TRUNCATED。"""
    result = CleanResult()
    if value is None:
        return result
    text = value if isinstance(value, str) else str(value)
    for ch in _ZERO_WIDTH:
        text = text.replace(ch, "")
    text = text.replace(" ", " ").replace("﻿", "")
    text = text.replace("\r\n", "").replace("\n", "").replace("\r", "")
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_len:
        text = text[:max_len]
        _warn(result, TEXT_TRUNCATED)
    result.value = text
    return result


__all__ = [
    "CleanResult",
    "clean_date",
    "clean_amount_fen",
    "clean_enum",
    "clean_bool",
    "clean_text",
    "load_synonym_table",
    "DATE_AMBIGUOUS",
    "DATE_INVALID",
    "DATE_OUT_OF_RANGE",
    "AMOUNT_RANGE",
    "AMOUNT_INVALID",
    "ENUM_UNKNOWN",
    "BOOL_UNKNOWN",
    "TEXT_TRUNCATED",
]
