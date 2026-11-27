"""批次级清洗：逐行清洗 + 未知枚举值汇总（带出现次数）。"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from .cleaning import (
    ENUM_UNKNOWN,
    CleanResult,
    clean_amount_fen,
    clean_bool,
    clean_date,
    clean_enum,
    clean_text,
    load_synonym_table,
)


@dataclass
class BatchSummary:
    """批次级汇总：unknown_enum[field][未知值] = 出现次数。"""

    total_rows: int = 0
    rows_with_warnings: int = 0
    rows_with_errors: int = 0
    unknown_enum: dict[str, dict[str, int]] = field(default_factory=dict)


def clean_batch(
    rows: list[dict],
    enum_tables: dict[str, dict[str, list[str]]],
    *,
    text_max_len: int = 200,
) -> tuple[list[dict[str, CleanResult]], BatchSummary]:
    """清洗一批行记录。

    每行字段：member_date（日期）、amount_text（金额文本）、
    status（枚举，用 enum_tables["status"]）、is_active（布尔）、
    note（单行文本）。未知枚举值在 summary.unknown_enum 中按字段
    与原值汇总出现次数。
    """
    cleaned_rows: list[dict[str, CleanResult]] = []
    unknown_counts: dict[str, Counter] = defaultdict(Counter)
    summary = BatchSummary(total_rows=len(rows))
    for row in rows:
        cleaned: dict[str, CleanResult] = {}
        cleaned["member_date"] = clean_date(row.get("member_date"))
        cleaned["amount_fen"] = clean_amount_fen(row.get("amount_text"))
        status_table = enum_tables.get("status", {})
        status = clean_enum(row.get("status"), status_table)
        cleaned["status"] = status
        if ENUM_UNKNOWN in status.warnings and status.value is not None:
            unknown_counts["status"][str(status.value)] += 1
        cleaned["is_active"] = clean_bool(row.get("is_active"))
        cleaned["note"] = clean_text(row.get("note"), max_len=text_max_len)
        if any(r.warnings for r in cleaned.values()):
            summary.rows_with_warnings += 1
        if any(r.errors for r in cleaned.values()):
            summary.rows_with_errors += 1
        cleaned_rows.append(cleaned)
    summary.unknown_enum = {
        field_name: dict(counter)
        for field_name, counter in unknown_counts.items()
        if counter
    }
    return cleaned_rows, summary


def load_default_tables(config_dir: str | Path) -> dict[str, dict[str, list[str]]]:
    """从配置目录加载全部同义词表（每字段一个 YAML 文件）。"""
    tables: dict[str, dict[str, list[str]]] = {}
    for path in sorted(Path(config_dir).glob("*.yaml")):
        tables[path.stem] = load_synonym_table(path)
    return tables


__all__ = ["BatchSummary", "clean_batch", "load_default_tables"]
