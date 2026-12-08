# -*- coding: utf-8 -*-
"""Mapping template persistence — user-confirmed field maps only."""

from __future__ import annotations

import json
from typing import Any, Optional

from restaurant_analytics.core.adapter_inspect import STANDARD_FIELDS
from restaurant_analytics.database.db_manager import execute, fetch_all, init_db


def list_templates() -> list[dict[str, Any]]:
    init_db()
    rows = fetch_all(
        """
        SELECT template_id, template_name, store_code, data_type, header_signature,
               confirmed, notes, created_at, updated_at, version, parent_template_id
        FROM mapping_templates
        ORDER BY updated_at DESC, template_id DESC
        """
    )
    return [dict(r) for r in rows]


def get_template(template_id: int) -> Optional[dict[str, Any]]:
    init_db()
    rows = fetch_all("SELECT * FROM mapping_templates WHERE template_id = ?", (template_id,))
    if not rows:
        return None
    tpl = dict(rows[0])
    fields = fetch_all(
        "SELECT * FROM mapping_template_fields WHERE template_id = ? ORDER BY id",
        (template_id,),
    )
    tpl["fields"] = [dict(f) for f in fields]
    return tpl


def find_template_by_signature(signature: str) -> Optional[dict[str, Any]]:
    init_db()
    rows = fetch_all(
        """
        SELECT template_id FROM mapping_templates
        WHERE header_signature = ? AND confirmed = 1
        ORDER BY updated_at DESC LIMIT 1
        """,
        (signature,),
    )
    if not rows:
        return None
    return get_template(int(rows[0]["template_id"]))


def save_template(
    *,
    template_name: str,
    header_signature: str,
    fields: list[dict[str, Any]],
    store_code: Optional[str] = None,
    data_type: str = "monthly_ledger",
    sheet_hints: Optional[dict] = None,
    notes: str = "",
    confirmed: bool = False,
) -> int:
    init_db()
    # pending fields cannot be confirmed overall
    pending = [
        f
        for f in fields
        if f.get("mapping_status") not in {"confirmed", "ignored"}
        and f.get("original_column_name")
        and not str(f.get("original_column_name", "")).startswith("(空列")
    ]
    if confirmed and pending:
        raise ValueError(
            "仍有字段处于待确认/推荐状态，不能标记模板为已确认："
            + ", ".join(f.get("original_column_name", "") for f in pending[:8])
        )

    # version: bump if same signature already has a confirmed template
    parent_id = None
    version = 1
    prev = fetch_all(
        """
        SELECT template_id, version FROM mapping_templates
        WHERE header_signature = ?
        ORDER BY COALESCE(version,1) DESC, template_id DESC LIMIT 1
        """,
        (header_signature,),
    )
    if prev:
        parent_id = int(prev[0]["template_id"])
        version = int(prev[0]["version"] or 1) + 1

    tid = execute(
        """
        INSERT INTO mapping_templates(
            template_name, store_code, data_type, header_signature, sheet_hints, confirmed, notes,
            version, parent_template_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            template_name,
            store_code,
            data_type,
            header_signature,
            json.dumps(sheet_hints or {}, ensure_ascii=False),
            1 if confirmed else 0,
            notes,
            version,
            parent_id,
        ),
    )
    for f in fields:
        execute(
            """
            INSERT INTO mapping_template_fields(
                template_id, source_sheet, original_column_name, column_index, sample_values,
                standard_field, mapping_status, confidence, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                tid,
                f.get("source_sheet"),
                f.get("original_column_name"),
                f.get("column_index"),
                json.dumps(f.get("sample_values") or [], ensure_ascii=False),
                f.get("standard_field"),
                f.get("mapping_status") or "pending",
                f.get("confidence"),
                f.get("notes"),
            ),
        )
    return int(tid)


def standard_field_options() -> list[tuple[str, str]]:
    return [("", "— 待确认 —")] + [(k, f"{v} ({k})") for k, v in STANDARD_FIELDS.items()]


def apply_template_to_structure(structure: dict[str, Any], template: dict[str, Any]) -> dict[str, Any]:
    """Overlay confirmed mappings onto inspection result; flag signature drift."""
    out = dict(structure)
    out["matched_template_id"] = template.get("template_id")
    out["template_name"] = template.get("template_name")
    sig_ok = structure.get("workbook_signature") == template.get("header_signature")
    out["signature_match"] = sig_ok
    if not sig_ok:
        out["signature_warning"] = "表头签名与已保存模板不一致，请重新检查映射。"
    by_key = {
        (f.get("source_sheet"), f.get("original_column_name")): f for f in template.get("fields", [])
    }
    for sheet in out.get("sheets", []):
        for col in sheet.get("columns", []):
            key = (sheet.get("sheet_name"), col.get("original_column_name"))
            hit = by_key.get(key)
            if hit and hit.get("mapping_status") == "confirmed":
                col["recommended_field"] = hit.get("standard_field")
                col["mapping_status"] = "confirmed"
                col["confidence"] = hit.get("confidence") or col.get("confidence")
    return out
