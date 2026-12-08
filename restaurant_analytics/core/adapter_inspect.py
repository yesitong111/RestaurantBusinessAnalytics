# -*- coding: utf-8 -*-
"""Workbook structure inspection for the Data Adapter Center (read-only)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Optional

import pandas as pd
from openpyxl import load_workbook

from restaurant_analytics.core.excel_reader import excel_serial_to_date, file_sha256, inspect_workbook

# Standard field catalog (mapping targets). Platform fields reserved, not auto-confirmed.
STANDARD_FIELDS = {
    "biz_date": "业务日期",
    "weekday": "星期",
    "category_l1": "一级支出目录",
    "category_l2": "二级支出目录",
    "amount": "金额",
    "amount_main": "主金额",
    "amount_sqb": "收钱吧",
    "channel_meituan": "美团渠道",
    "channel_taobao": "淘宝渠道",
    "channel_jd": "京东渠道",
    "channel_other": "其他渠道",
    "remark": "备注",
    "remittance_type": "回款类型",
    "remittance_date": "回款日期",
    "remittance_amount": "回款金额",
    "ignore": "忽略该列",
    # reserved platform fields — never auto-confirm
    "order_amount": "订单金额（预留）",
    "merchant_net": "商家实收（预留）",
    "platform_subsidy": "平台优惠（预留）",
    "refund": "退款（预留）",
    "platform_fee": "平台服务费（预留）",
    "settlement_amount": "实际结算金额（预留）",
}

_RESERVED_PLATFORM = {
    "order_amount",
    "merchant_net",
    "platform_subsidy",
    "refund",
    "platform_fee",
    "settlement_amount",
}

_NAME_HINTS = [
    (("日期", "业务日期", "营业日"), "biz_date", "high"),
    (("星期", "周几"), "weekday", "high"),
    (("一级目录", "一级分类"), "category_l1", "high"),
    (("二级目录", "二级分类", "明细项目"), "category_l2", "medium"),
    (("美团",), "channel_meituan", "high"),
    (("淘宝",), "channel_taobao", "high"),
    (("京东",), "channel_jd", "high"),
    (("其他",), "channel_other", "medium"),
    (("收钱吧",), "amount_sqb", "high"),
    (("类型",), "remittance_type", "medium"),
    (("回款日期", "到账日期"), "remittance_date", "high"),
    (("回款金额", "结算金额"), "remittance_amount", "high"),
    (("备注", "说明"), "remark", "high"),
    (("业务日期", "营业日", "日期"), "biz_date", "high"),
    (("金额", "合计", "金额(元)"), "amount", "medium"),
]


def header_signature(headers: list[str]) -> str:
    norm = [re.sub(r"\s+", "", h.strip().lower()) for h in headers if h and h.strip()]
    blob = "|".join(sorted(norm))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:24]


def _guess_field(col_name: str, samples: list[Any]) -> tuple[Optional[str], str, str]:
    """Return (standard_field|None, confidence, status). Never auto-confirm reserved platform fields."""
    name = (col_name or "").strip()
    if not name:
        return None, "low", "pending"

    for keys, field, conf in _NAME_HINTS:
        if any(k in name for k in keys):
            if field in _RESERVED_PLATFORM:
                return field, "low", "pending"
            # amount is ambiguous across income/expense/remit — keep recommended only
            status = "recommended" if conf == "high" and field != "amount" else "recommended"
            return field, conf, status

    # value-based soft hints
    dates = sum(1 for s in samples if excel_serial_to_date(s) is not None)
    nums = 0
    for s in samples:
        try:
            if s is not None and str(s).strip() != "" and float(s) == float(s):
                nums += 1
        except Exception:
            pass
    if dates >= max(2, len(samples) // 2) and "日期" not in name:
        return "biz_date", "low", "pending"
    if nums >= max(2, len(samples) // 2) and not name:
        return "amount", "low", "pending"
    return None, "low", "pending"


def inspect_structure(path: Path) -> dict[str, Any]:
    path = Path(path)
    info = inspect_workbook(path)
    wb = load_workbook(path, data_only=False, read_only=False)
    sheets_out: list[dict[str, Any]] = []

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        merged = [str(r) for r in ws.merged_cells.ranges]
        matrix = pd.read_excel(path, sheet_name=sheet_name, header=None, engine="openpyxl")
        header_row_idx = 1 if matrix.shape[0] > 1 else 0
        headers = []
        if matrix.shape[0] > header_row_idx:
            headers = [
                str(x).strip() if pd.notna(x) else ""
                for x in list(matrix.iloc[header_row_idx].values)
            ]
        # drop trailing empties
        while headers and headers[-1] == "":
            headers.pop()

        columns = []
        for idx, h in enumerate(headers):
            samples: list[Any] = []
            for r in range(header_row_idx + 1, min(header_row_idx + 6, matrix.shape[0])):
                if idx < matrix.shape[1]:
                    val = matrix.iat[r, idx]
                    if pd.notna(val):
                        samples.append(val if not hasattr(val, "item") else val)
            field, conf, status = _guess_field(h, samples)
            columns.append(
                {
                    "column_index": idx,
                    "original_column_name": h or f"(空列{idx})",
                    "sample_values": [str(s) for s in samples[:5]],
                    "recommended_field": field,
                    "confidence": conf,
                    "mapping_status": status if field else "pending",
                    "needs_confirm": True,  # always require human confirm
                }
            )

        formula_count = len(info.formulas_by_sheet.get(sheet_name, []))
        sheets_out.append(
            {
                "sheet_name": sheet_name,
                "max_row": ws.max_row,
                "max_column": ws.max_column,
                "header_row_index": header_row_idx,
                "headers": headers,
                "header_signature": header_signature(headers),
                "merged_cells": merged[:50],
                "merged_count": len(merged),
                "formula_count": formula_count,
                "columns": columns,
                "preview_rows": matrix.head(8).astype(object).where(pd.notna(matrix.head(8)), "").astype(str).values.tolist(),
            }
        )
    wb.close()

    return {
        "filename": info.filename,
        "sha256": info.sha256,
        "size_bytes": info.size_bytes,
        "sheet_names": info.sheet_names,
        "sheets": sheets_out,
        "workbook_signature": header_signature(
            [h for s in sheets_out for h in s.get("headers", [])]
        ),
        "parser_version": "v1.3.0",
        "note": "映射推荐仅供参考，必须人工确认后才能用于正式导入。",
    }


def dump_structure_json(structure: dict[str, Any]) -> str:
    return json.dumps(structure, ensure_ascii=False, indent=2)
