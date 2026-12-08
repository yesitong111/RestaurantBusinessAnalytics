# -*- coding: utf-8 -*-
"""Map workbook content into normalized record dicts."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from .excel_reader import detect_income_template, excel_serial_to_date, read_sheet_matrix

STORE_HINTS = [
    ("fruit_east", ["果切门店A", "果坊", "fruit_east", "百果蜂"]),
    ("noodle_plaza", ["米线门店A", "下沙", "plaza", "宝龙"]),
    ("noodle_golden", ["米线门店C", "金座", "golden", "杭海"]),
    ("noodle_east", ["米线门店B", "东沙", "noodle_east", "蒙自源"]),
]


def guess_store_code(filename: str) -> str | None:
    name = filename.lower()
    # Portfolio-safe names first, then legacy research aliases for local files
    if "果切门店a" in name or "fruit" in name or "果坊" in filename or "百果" in filename:
        return "fruit_east"
    if "米线门店a" in name or "plaza" in name or "下沙" in filename or "宝龙" in filename:
        return "noodle_plaza"
    if "米线门店c" in name or "golden" in name or "金座" in filename or "杭海" in filename:
        return "noodle_golden"
    if "米线门店b" in name or "noodle_east" in name:
        return "noodle_east"
    if "东沙" in filename and ("果" in filename or "百果" in filename):
        return "fruit_east"
    if "东沙" in filename and "百果" not in filename and "果" not in filename:
        return "noodle_east"
    return None


def _to_float(value: Any) -> float | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(",", "")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def parse_expense(df: pd.DataFrame) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if df.shape[0] < 3:
        return rows
    last_date = None
    for idx in range(2, len(df)):
        raw = df.iloc[idx]
        if raw.isna().all():
            continue
        values = list(raw.values) + [None] * 5
        date_raw, l1, l2, amount_raw, remark = values[:5]
        if pd.isna(l1) and pd.isna(l2) and pd.isna(amount_raw):
            continue
        parsed_date = excel_serial_to_date(date_raw)
        date_filled = 0
        if parsed_date is None and last_date is not None:
            parsed_date = last_date
            date_filled = 1
        if parsed_date is not None:
            last_date = parsed_date
        rows.append(
            {
                "source_row": idx + 1,
                "biz_date": parsed_date.strftime("%Y-%m-%d") if parsed_date is not None else None,
                "date_filled": date_filled,
                "category_l1": None if pd.isna(l1) else str(l1).strip(),
                "category_l2": None if pd.isna(l2) else str(l2).strip(),
                "amount": _to_float(amount_raw),
                "remark": None if pd.isna(remark) else str(remark).strip(),
                "amount_raw": amount_raw,
            }
        )
    return rows


def parse_income(df: pd.DataFrame) -> tuple[str, list[dict[str, Any]], list[dict[str, Any]]]:
    template = detect_income_template(df)
    daily: list[dict[str, Any]] = []
    remits: list[dict[str, Any]] = []
    if df.shape[0] < 3:
        return template, daily, remits

    if template == "fruit_channels":
        for idx in range(2, len(df)):
            raw = list(df.iloc[idx].values) + [None] * 14
            d = excel_serial_to_date(raw[0])
            if d is None and pd.isna(raw[2]) and pd.isna(raw[3]) and pd.isna(raw[4]):
                # maybe remittance side
                rd = excel_serial_to_date(raw[9])
                amt = _to_float(raw[11])
                if rd is not None or amt is not None:
                    remits.append(
                        {
                            "source_row": idx + 1,
                            "biz_date": rd.strftime("%Y-%m-%d") if rd is not None else None,
                            "remittance_type": None if pd.isna(raw[10]) else str(raw[10]),
                            "amount": amt,
                            "remark": None if pd.isna(raw[12]) else str(raw[12]),
                        }
                    )
                continue
            meituan = _to_float(raw[2])
            taobao = _to_float(raw[3])
            jd = _to_float(raw[4])
            other = _to_float(raw[5])
            registered = _to_float(raw[6])
            if registered is None:
                parts = [x for x in [meituan, taobao, jd, other] if x is not None]
                registered = sum(parts) if parts else None
            if d is None and registered is None:
                continue
            daily.append(
                {
                    "source_row": idx + 1,
                    "biz_date": d.strftime("%Y-%m-%d") if d is not None else None,
                    "weekday": None if pd.isna(raw[1]) else str(raw[1]),
                    "template_type": template,
                    "amount_main": registered,
                    "amount_sqb": None,
                    "channel_meituan": meituan,
                    "channel_taobao": taobao,
                    "channel_jd": jd,
                    "channel_other": other,
                    "amount_registered": registered,
                    "remark": None if pd.isna(raw[7]) else str(raw[7]),
                }
            )
            rd = excel_serial_to_date(raw[9])
            amt = _to_float(raw[11])
            if rd is not None or (amt is not None and amt != 0):
                remits.append(
                    {
                        "source_row": idx + 1,
                        "biz_date": rd.strftime("%Y-%m-%d") if rd is not None else None,
                        "remittance_type": None if pd.isna(raw[10]) else str(raw[10]),
                        "amount": amt,
                        "remark": None if pd.isna(raw[12]) else str(raw[12]),
                    }
                )
        return template, daily, remits

    if template == "simple_total":
        for idx in range(2, len(df)):
            raw = list(df.iloc[idx].values) + [None] * 10
            d = excel_serial_to_date(raw[0])
            amt = _to_float(raw[2])
            # stop left panel if looks like header repeated
            if isinstance(raw[0], str) and "日期" in str(raw[0]):
                continue
            if d is not None or amt is not None:
                daily.append(
                    {
                        "source_row": idx + 1,
                        "biz_date": d.strftime("%Y-%m-%d") if d is not None else None,
                        "weekday": None if pd.isna(raw[1]) else str(raw[1]),
                        "template_type": template,
                        "amount_main": amt,
                        "amount_sqb": None,
                        "channel_meituan": None,
                        "channel_taobao": None,
                        "channel_jd": None,
                        "channel_other": None,
                        "amount_registered": amt,
                        "remark": None if pd.isna(raw[3]) else str(raw[3]),
                    }
                )
            rd = excel_serial_to_date(raw[5])
            ramt = _to_float(raw[7])
            # skip if right side labels
            if isinstance(raw[5], str) and ("日期" in str(raw[5]) or "回款" in str(raw[5]) or "收钱" in str(raw[5])):
                continue
            if rd is not None or (ramt is not None and ramt != 0):
                remits.append(
                    {
                        "source_row": idx + 1,
                        "biz_date": rd.strftime("%Y-%m-%d") if rd is not None else None,
                        "remittance_type": "公司回款",
                        "amount": ramt,
                        "remark": None if pd.isna(raw[8]) else str(raw[8]),
                    }
                )
        return template, daily, remits

    if template == "total_plus_sqb":
        for idx in range(2, len(df)):
            raw = list(df.iloc[idx].values) + [None] * 12
            # skip secondary headers in remittance area
            left_label = str(raw[0]) if pd.notna(raw[0]) else ""
            right_label = str(raw[6]) if pd.notna(raw[6]) else ""
            if "日期" in left_label or "回馈" in right_label or right_label == "日期":
                # still allow remittance numeric rows without left date
                pass

            d = excel_serial_to_date(raw[0])
            main = _to_float(raw[2])
            sqb = _to_float(raw[3])
            if d is not None or main is not None or sqb is not None:
                if not (isinstance(raw[0], str) and "日期" in str(raw[0])):
                    registered = None
                    parts = [x for x in [main, sqb] if x is not None]
                    if parts:
                        registered = sum(parts)
                    daily.append(
                        {
                            "source_row": idx + 1,
                            "biz_date": d.strftime("%Y-%m-%d") if d is not None else None,
                            "weekday": None if pd.isna(raw[1]) else str(raw[1]),
                            "template_type": template,
                            "amount_main": main,
                            "amount_sqb": sqb,
                            "channel_meituan": None,
                            "channel_taobao": None,
                            "channel_jd": None,
                            "channel_other": None,
                            "amount_registered": registered,
                            "remark": None if pd.isna(raw[4]) else str(raw[4]),
                        }
                    )

            rd = excel_serial_to_date(raw[6])
            ramt = _to_float(raw[8])
            if isinstance(raw[6], str) and (
                "日期" in str(raw[6]) or "回款" in str(raw[6]) or "回馈" in str(raw[6])
            ):
                continue
            if rd is not None or (ramt is not None and ramt != 0):
                remits.append(
                    {
                        "source_row": idx + 1,
                        "biz_date": rd.strftime("%Y-%m-%d") if rd is not None else None,
                        "remittance_type": "公司回款",
                        "amount": ramt,
                        "remark": None if pd.isna(raw[9]) else str(raw[9]),
                    }
                )
        return template, daily, remits

    return template, daily, remits


def parse_workbook(path: Path) -> dict[str, Any]:
    path = Path(path)
    expense_df = read_sheet_matrix(path, "支出") if _has_sheet(path, "支出") else pd.DataFrame()
    income_df = read_sheet_matrix(path, "收入") if _has_sheet(path, "收入") else pd.DataFrame()

    expense_rows = parse_expense(expense_df) if not expense_df.empty else []
    template, income_rows, remit_rows = (
        parse_income(income_df) if not income_df.empty else ("unknown", [], [])
    )

    dates = [
        r["biz_date"]
        for r in expense_rows + income_rows + remit_rows
        if r.get("biz_date")
    ]
    return {
        "path": path,
        "store_code_guess": guess_store_code(path.name),
        "expense_rows": expense_rows,
        "income_template": template,
        "income_rows": income_rows,
        "remit_rows": remit_rows,
        "coverage_start": min(dates) if dates else None,
        "coverage_end": max(dates) if dates else None,
        "period_label": (min(dates)[:7] if dates else None),
    }


def _has_sheet(path: Path, name: str) -> bool:
    xl = pd.ExcelFile(path, engine="openpyxl")
    return name in xl.sheet_names
