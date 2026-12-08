# -*- coding: utf-8 -*-
"""Parse workbooks using user-confirmed mapping templates.

Falls back is handled by callers (legacy data_mapper). Unconfirmed fields never
contribute to formal metrics.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import pandas as pd

from restaurant_analytics.core.data_mapper import _to_float, guess_store_code
from restaurant_analytics.core.excel_reader import excel_serial_to_date, read_sheet_matrix
from restaurant_analytics.core.mapping_service import get_template


REQUIRED_EXPENSE = ["amount"]
REQUIRED_INCOME_ANY = [
    ("fruit", ["channel_meituan", "channel_taobao", "channel_jd", "channel_other"]),
    ("sqb", ["amount_main", "amount_sqb"]),
    ("simple", ["amount", "amount_main"]),
]


def _confirmed_map(template: dict[str, Any], sheet_name: str) -> dict[str, int]:
    """standard_field -> column_index (first confirmed wins per field)."""
    out: dict[str, int] = {}
    for f in template.get("fields", []):
        if f.get("mapping_status") != "confirmed":
            continue
        if f.get("source_sheet") and f.get("source_sheet") != sheet_name:
            continue
        std = f.get("standard_field")
        if not std or std == "ignore":
            continue
        if f.get("column_index") is None:
            continue
        # allow remittance_amount etc.; first binding kept
        out.setdefault(std, int(f["column_index"]))
    return out


def _cell(values: list[Any], idx: Optional[int]) -> Any:
    if idx is None or idx < 0 or idx >= len(values):
        return None
    return values[idx]


def _missing_required(field_map: dict[str, int], kind: str) -> list[str]:
    if kind == "expense":
        return [f for f in REQUIRED_EXPENSE if f not in field_map]
    # income: at least one strategy
    for _name, opts in REQUIRED_INCOME_ANY:
        if any(o in field_map for o in opts):
            return []
    return ["amount|amount_main|channels|amount_sqb（至少确认一种收入金额来源）"]


def parse_expense_mapped(df: pd.DataFrame, field_map: dict[str, int]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if df.shape[0] < 3:
        return rows
    last_date = None
    i_date = field_map.get("biz_date")
    i_l1 = field_map.get("category_l1")
    i_l2 = field_map.get("category_l2")
    i_amt = field_map.get("amount")
    i_remark = field_map.get("remark")
    for idx in range(2, len(df)):
        raw = list(df.iloc[idx].values)
        if all(pd.isna(x) for x in raw):
            continue
        date_raw = _cell(raw, i_date)
        l1 = _cell(raw, i_l1)
        l2 = _cell(raw, i_l2)
        amount_raw = _cell(raw, i_amt)
        remark = _cell(raw, i_remark)
        if pd.isna(l1) if l1 is not None else True:
            if (l2 is None or (isinstance(l2, float) and pd.isna(l2))) and (
                amount_raw is None or (isinstance(amount_raw, float) and pd.isna(amount_raw))
            ):
                continue
        parsed_date = excel_serial_to_date(date_raw) if i_date is not None else None
        date_filled = 0
        if parsed_date is None and last_date is not None and i_date is not None:
            parsed_date = last_date
            date_filled = 1
        if parsed_date is not None:
            last_date = parsed_date
        rows.append(
            {
                "source_row": idx + 1,
                "source_sheet": "支出",
                "biz_date": parsed_date.strftime("%Y-%m-%d") if parsed_date is not None else None,
                "date_filled": date_filled,
                "category_l1": None if l1 is None or (isinstance(l1, float) and pd.isna(l1)) else str(l1).strip(),
                "category_l2": None if l2 is None or (isinstance(l2, float) and pd.isna(l2)) else str(l2).strip(),
                "amount": _to_float(amount_raw),
                "remark": None if remark is None or (isinstance(remark, float) and pd.isna(remark)) else str(remark).strip(),
                "amount_raw": amount_raw,
                "field_provenance": {
                    "biz_date": {"column_index": i_date, "original_value": None if date_raw is None else str(date_raw)},
                    "amount": {"column_index": i_amt, "original_value": None if amount_raw is None else str(amount_raw)},
                },
            }
        )
    return rows


def parse_income_mapped(df: pd.DataFrame, field_map: dict[str, int]) -> tuple[str, list[dict], list[dict]]:
    daily: list[dict[str, Any]] = []
    remits: list[dict[str, Any]] = []
    if df.shape[0] < 3:
        return "mapped_custom", daily, remits

    has_channels = any(k in field_map for k in ("channel_meituan", "channel_taobao", "channel_jd", "channel_other"))
    has_sqb = "amount_sqb" in field_map
    if has_channels:
        template = "fruit_channels"
    elif has_sqb:
        template = "total_plus_sqb"
    else:
        template = "simple_total"

    i_date = field_map.get("biz_date")
    i_wd = field_map.get("weekday")
    i_amt = field_map.get("amount") or field_map.get("amount_main")
    i_main = field_map.get("amount_main") or field_map.get("amount")
    i_sqb = field_map.get("amount_sqb")
    i_mt = field_map.get("channel_meituan")
    i_tb = field_map.get("channel_taobao")
    i_jd = field_map.get("channel_jd")
    i_ot = field_map.get("channel_other")
    i_remark = field_map.get("remark")
    i_rdate = field_map.get("remittance_date")
    i_rtype = field_map.get("remittance_type")
    i_ramt = field_map.get("remittance_amount")

    for idx in range(2, len(df)):
        raw = list(df.iloc[idx].values)
        if all(pd.isna(x) for x in raw):
            continue

        d = excel_serial_to_date(_cell(raw, i_date)) if i_date is not None else None
        meituan = _to_float(_cell(raw, i_mt)) if i_mt is not None else None
        taobao = _to_float(_cell(raw, i_tb)) if i_tb is not None else None
        jd = _to_float(_cell(raw, i_jd)) if i_jd is not None else None
        other = _to_float(_cell(raw, i_ot)) if i_ot is not None else None
        main = _to_float(_cell(raw, i_main)) if i_main is not None else None
        sqb = _to_float(_cell(raw, i_sqb)) if i_sqb is not None else None
        amt = _to_float(_cell(raw, i_amt)) if i_amt is not None else None

        registered = None
        if template == "fruit_channels":
            parts = [x for x in [meituan, taobao, jd, other] if x is not None]
            registered = sum(parts) if parts else amt
        elif template == "total_plus_sqb":
            parts = [x for x in [main, sqb] if x is not None]
            registered = sum(parts) if parts else None
        else:
            registered = amt if amt is not None else main

        remark = _cell(raw, i_remark)
        weekday = _cell(raw, i_wd)
        if d is not None or registered is not None:
            # skip header-like text rows
            date_cell = _cell(raw, i_date)
            if isinstance(date_cell, str) and "日期" in date_cell:
                pass
            else:
                daily.append(
                    {
                        "source_row": idx + 1,
                        "source_sheet": "收入",
                        "biz_date": d.strftime("%Y-%m-%d") if d is not None else None,
                        "weekday": None if weekday is None or (isinstance(weekday, float) and pd.isna(weekday)) else str(weekday),
                        "template_type": template,
                        "amount_main": main if template != "fruit_channels" else registered,
                        "amount_sqb": sqb,
                        "channel_meituan": meituan,
                        "channel_taobao": taobao,
                        "channel_jd": jd,
                        "channel_other": other,
                        "amount_registered": registered,
                        "remark": None if remark is None or (isinstance(remark, float) and pd.isna(remark)) else str(remark).strip(),
                        "field_provenance": {
                            "amount_registered": {
                                "derived_from": template,
                                "original_components": {
                                    "amount": None if amt is None else str(amt),
                                    "main": None if main is None else str(main),
                                    "sqb": None if sqb is None else str(sqb),
                                },
                            }
                        },
                    }
                )

        if i_ramt is not None or i_rdate is not None:
            rd = excel_serial_to_date(_cell(raw, i_rdate)) if i_rdate is not None else None
            ramt = _to_float(_cell(raw, i_ramt)) if i_ramt is not None else None
            rtype = _cell(raw, i_rtype)
            if rd is not None or (ramt is not None and ramt != 0):
                remits.append(
                    {
                        "source_row": idx + 1,
                        "source_sheet": "收入",
                        "biz_date": rd.strftime("%Y-%m-%d") if rd is not None else None,
                        "remittance_type": None
                        if rtype is None or (isinstance(rtype, float) and pd.isna(rtype))
                        else str(rtype),
                        "amount": ramt,
                        "remark": None,
                        "field_provenance": {
                            "amount": {"column_index": i_ramt, "original_value": None if ramt is None else str(ramt)}
                        },
                    }
                )

    return template, daily, remits


def parse_workbook_with_template(path: Path, template: dict[str, Any]) -> dict[str, Any]:
    path = Path(path)
    missing: list[str] = []
    warnings: list[str] = []

    expense_df = read_sheet_matrix(path, "支出") if _has_sheet(path, "支出") else pd.DataFrame()
    income_df = read_sheet_matrix(path, "收入") if _has_sheet(path, "收入") else pd.DataFrame()

    exp_map = _confirmed_map(template, "支出")
    inc_map = _confirmed_map(template, "收入")

    miss_e = _missing_required(exp_map, "expense") if not expense_df.empty else []
    miss_i = _missing_required(inc_map, "income") if not income_df.empty else []
    missing.extend([f"支出缺少确认字段: {x}" for x in miss_e])
    missing.extend([f"收入缺少确认字段: {x}" for x in miss_i])

    # pending fields noted
    pending = [
        f.get("original_column_name")
        for f in template.get("fields", [])
        if f.get("mapping_status") not in {"confirmed", "ignored"}
        and f.get("original_column_name")
        and not str(f.get("original_column_name")).startswith("(空列")
    ]
    if pending:
        warnings.append("未确认字段不参与正式计算: " + ", ".join(pending[:12]))

    expense_rows = parse_expense_mapped(expense_df, exp_map) if not expense_df.empty and not miss_e else []
    if miss_i:
        template_type, income_rows, remit_rows = "unknown", [], []
    else:
        template_type, income_rows, remit_rows = (
            parse_income_mapped(income_df, inc_map) if not income_df.empty else ("mapped_custom", [], [])
        )

    dates = [r["biz_date"] for r in expense_rows + income_rows + remit_rows if r.get("biz_date")]
    return {
        "path": path,
        "store_code_guess": guess_store_code(path.name),
        "expense_rows": expense_rows,
        "income_template": template_type,
        "income_rows": income_rows,
        "remit_rows": remit_rows,
        "coverage_start": min(dates) if dates else None,
        "coverage_end": max(dates) if dates else None,
        "period_label": (min(dates)[:7] if dates else None),
        "mapping_template_id": template.get("template_id"),
        "mapping_template_name": template.get("template_name"),
        "mapping_template_version": template.get("version"),
        "parser_mode": "mapped_template",
        "mapping_missing_fields": missing,
        "mapping_warnings": warnings,
    }


def _has_sheet(path: Path, name: str) -> bool:
    xl = pd.ExcelFile(path, engine="openpyxl")
    return name in xl.sheet_names
