# -*- coding: utf-8 -*-
"""Read-only Excel helpers. Never writes source workbooks."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

import pandas as pd
from openpyxl import load_workbook


@dataclass
class WorkbookInfo:
    path: Path
    filename: str
    size_bytes: int
    sha256: str
    sheet_names: list[str]
    formulas_by_sheet: dict[str, list[dict[str, Any]]] = field(default_factory=dict)


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect_workbook(path: Path) -> WorkbookInfo:
    path = Path(path)
    wb = load_workbook(path, data_only=False, read_only=False)
    formulas: dict[str, list[dict[str, Any]]] = {}
    for name in wb.sheetnames:
        ws = wb[name]
        items = []
        for row in ws.iter_rows(min_row=1, max_row=ws.max_row or 1, max_col=ws.max_column or 1):
            for cell in row:
                val = cell.value
                if isinstance(val, str) and val.startswith("="):
                    items.append({"addr": cell.coordinate, "formula": val})
        formulas[name] = items
    info = WorkbookInfo(
        path=path,
        filename=path.name,
        size_bytes=path.stat().st_size,
        sha256=file_sha256(path),
        sheet_names=list(wb.sheetnames),
        formulas_by_sheet=formulas,
    )
    wb.close()
    return info


def read_sheet_matrix(path: Path, sheet_name: str) -> pd.DataFrame:
    """Return raw sheet as DataFrame without assuming headers."""
    return pd.read_excel(path, sheet_name=sheet_name, header=None, engine="openpyxl")


def detect_income_template(df: pd.DataFrame) -> str:
    """Detect income layout from header row (expected at index 1)."""
    if df.shape[0] < 2:
        return "unknown"
    headers = [str(x).strip() if pd.notna(x) else "" for x in list(df.iloc[1].values)]
    joined = "|".join(headers)
    if "美团" in joined and "淘宝" in joined:
        return "fruit_channels"
    if "收钱吧" in joined:
        return "total_plus_sqb"
    if headers[:4] == ["日期", "星期", "金额", "备注"]:
        return "simple_total"
    return "unknown"


def excel_serial_to_date(value: Any) -> Optional[pd.Timestamp]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, str) and not value.strip():
        return None
    ts = pd.to_datetime(value, errors="coerce")
    if pd.notna(ts):
        return pd.Timestamp(ts).normalize()
    # Excel serial
    try:
        num = float(value)
        if 20000 < num < 90000:
            return pd.to_datetime(num, unit="D", origin="1899-12-30").normalize()
    except Exception:
        return None
    return None
