# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import Optional

import pandas as pd

from restaurant_analytics.database.db_manager import fetch_all


def _active_batch_filter() -> str:
    return "b.status = 'imported'"


def load_expense_frame(store_ids: Optional[list[int]] = None) -> pd.DataFrame:
    sql = f"""
        SELECT e.*, s.brand_name, s.store_name, s.business_type, s.store_code,
               (s.brand_name || '·' || s.store_name) AS store_label
        FROM expense_lines e
        JOIN import_batches b ON b.batch_id = e.batch_id
        JOIN stores s ON s.store_id = e.store_id
        WHERE {_active_batch_filter()}
    """
    rows = fetch_all(sql)
    df = pd.DataFrame([dict(r) for r in rows])
    if df.empty:
        return df
    if store_ids:
        df = df[df["store_id"].isin(store_ids)]
    return df


def load_income_frame(store_ids: Optional[list[int]] = None) -> pd.DataFrame:
    sql = f"""
        SELECT i.*, s.brand_name, s.store_name, s.business_type, s.store_code,
               (s.brand_name || '·' || s.store_name) AS store_label
        FROM income_daily i
        JOIN import_batches b ON b.batch_id = i.batch_id
        JOIN stores s ON s.store_id = i.store_id
        WHERE {_active_batch_filter()}
    """
    rows = fetch_all(sql)
    df = pd.DataFrame([dict(r) for r in rows])
    if df.empty:
        return df
    if store_ids:
        df = df[df["store_id"].isin(store_ids)]
    return df


def load_remit_frame(store_ids: Optional[list[int]] = None) -> pd.DataFrame:
    sql = f"""
        SELECT r.*, s.brand_name, s.store_name, s.store_code,
               (s.brand_name || '·' || s.store_name) AS store_label
        FROM income_remittance r
        JOIN import_batches b ON b.batch_id = r.batch_id
        JOIN stores s ON s.store_id = r.store_id
        WHERE {_active_batch_filter()}
    """
    rows = fetch_all(sql)
    df = pd.DataFrame([dict(r) for r in rows])
    if df.empty:
        return df
    if store_ids:
        df = df[df["store_id"].isin(store_ids)]
    return df


def filter_by_date(df: pd.DataFrame, start: Optional[str], end: Optional[str]) -> pd.DataFrame:
    if df.empty or "biz_date" not in df.columns:
        return df
    out = df.copy()
    if start:
        out = out[out["biz_date"] >= start]
    if end:
        out = out[out["biz_date"] <= end]
    return out


def kpi_snapshot(
    expense: pd.DataFrame,
    income: pd.DataFrame,
    remit: pd.DataFrame,
) -> dict:
    expense_total = float(expense["amount"].fillna(0).sum()) if not expense.empty else 0.0
    income_total = (
        float(income["amount_registered"].fillna(0).sum()) if not income.empty else 0.0
    )
    remit_total = float(remit["amount"].fillna(0).sum()) if not remit.empty else 0.0
    stores = set()
    if not expense.empty:
        stores |= set(expense["store_id"].unique())
    if not income.empty:
        stores |= set(income["store_id"].unique())
    dates = []
    for frame, col in ((expense, "biz_date"), (income, "biz_date")):
        if not frame.empty and col in frame.columns:
            dates.extend([d for d in frame[col].dropna().tolist() if d])
    return {
        "store_count": len(stores),
        "expense_total": round(expense_total, 2),
        "registered_income_total": round(income_total, 2),
        "remittance_total": round(remit_total, 2),
        "balance_working_assumption": round(income_total - expense_total, 2),
        "coverage_start": min(dates) if dates else None,
        "coverage_end": max(dates) if dates else None,
        "supports_order_metrics": False,
        "supports_gross_margin": False,
    }
