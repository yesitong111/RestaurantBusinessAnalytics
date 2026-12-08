# -*- coding: utf-8 -*-
"""Row-level provenance lookup without fabricating sources."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import pandas as pd

from restaurant_analytics.core.excel_reader import read_sheet_matrix
from restaurant_analytics.core.mapping_service import get_template
from restaurant_analytics.database.db_manager import fetch_all, format_store_label, init_db


def lookup_batch(batch_id: int) -> Optional[dict[str, Any]]:
    init_db()
    rows = fetch_all(
        """
        SELECT b.*, s.brand_name, s.store_name, s.store_code,
               sf.original_filename AS source_original_filename,
               sf.stored_path AS source_stored_path
        FROM import_batches b
        LEFT JOIN stores s ON s.store_id = b.store_id
        LEFT JOIN source_files sf ON sf.source_file_id = b.source_file_id
        WHERE b.batch_id = ?
        """,
        (batch_id,),
    )
    return dict(rows[0]) if rows else None


def explain_fact_row(
    *,
    batch_id: int,
    source_row: Optional[int],
    source_sheet: Optional[str] = None,
) -> dict[str, Any]:
    """Return provenance package; mark incomplete instead of inventing."""
    batch = lookup_batch(batch_id)
    if not batch:
        return {"complete": False, "reason": "找不到导入批次"}

    out: dict[str, Any] = {
        "complete": True,
        "batch_id": batch_id,
        "source_filename": batch.get("source_filename"),
        "source_file_id": batch.get("source_file_id"),
        "stored_path": batch.get("stored_path") or batch.get("source_stored_path"),
        "source_sheet": source_sheet,
        "source_row": source_row,
        "mapping_template_id": batch.get("mapping_template_id"),
        "parser_version": batch.get("parser_version"),
        "import_strategy": batch.get("import_strategy"),
        "imported_at": batch.get("imported_at"),
        "store_label": format_store_label(batch.get("brand_name"), batch.get("store_name")),
        "raw_row_values": None,
        "mapped_fields": None,
        "notes": [],
    }

    tpl = None
    if batch.get("mapping_template_id"):
        tpl = get_template(int(batch["mapping_template_id"]))
        if tpl:
            out["mapping_template_name"] = tpl.get("template_name")
            out["mapping_template_version"] = tpl.get("version")

    path = batch.get("stored_path") or batch.get("source_stored_path")
    if not path or not Path(path).exists():
        out["complete"] = False
        out["reason"] = "本地原始文件副本不存在（可能已被清理）；批次元数据仍可查看。"
        out["notes"].append("未编造单元格原值")
        return out

    if not source_sheet or not source_row:
        out["complete"] = False
        out["reason"] = "缺少 source_sheet 或 source_row，无法定位原始单元格。"
        return out

    try:
        df = read_sheet_matrix(Path(path), source_sheet)
        if source_row < 1 or source_row > len(df):
            out["complete"] = False
            out["reason"] = f"行号 {source_row} 超出 Sheet 范围"
            return out
        raw = df.iloc[source_row - 1]
        out["raw_row_values"] = [
            None if pd.isna(v) else (str(v) if not isinstance(v, (int, float)) else v)
            for v in list(raw.values)[:16]
        ]
        if tpl:
            mapped = []
            for f in tpl.get("fields", []):
                if f.get("source_sheet") != source_sheet:
                    continue
                if f.get("mapping_status") != "confirmed":
                    continue
                idx = f.get("column_index")
                val = None
                if idx is not None and idx < len(raw):
                    cell = raw.iloc[idx]
                    val = None if pd.isna(cell) else cell
                mapped.append(
                    {
                        "original_column_name": f.get("original_column_name"),
                        "standard_field": f.get("standard_field"),
                        "original_value": None if val is None else str(val),
                        "column_index": idx,
                    }
                )
            out["mapped_fields"] = mapped
        else:
            out["notes"].append("该批次未绑定映射模板（可能为旧版三模板硬编码解析）")
    except Exception as exc:  # noqa: BLE001
        out["complete"] = False
        out["reason"] = f"读取原始文件失败: {exc}"
    return out
