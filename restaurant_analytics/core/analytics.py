# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import Optional

import pandas as pd

from restaurant_analytics.database.db_manager import fetch_all, init_db


def _active_batch_filter() -> str:
    return "b.status = 'imported'"


def list_stores() -> list[dict]:
    init_db()
    return [dict(r) for r in fetch_all("SELECT * FROM stores ORDER BY store_id")]


def last_import_time() -> Optional[str]:
    rows = fetch_all(
        f"""
        SELECT MAX(imported_at) AS last_import
        FROM import_batches b
        WHERE {_active_batch_filter()}
        """
    )
    return rows[0]["last_import"] if rows else None


def load_expense_frame(store_ids: Optional[list[int]] = None) -> pd.DataFrame:
    sql = f"""
        SELECT e.*, s.brand_name, s.store_name, s.business_type, s.store_code,
               (s.brand_name || '·' || s.store_name) AS store_label
        FROM expense_lines e
        JOIN import_batches b ON b.batch_id = e.batch_id
        JOIN stores s ON s.store_id = e.store_id
        WHERE {_active_batch_filter()}
    """
    df = pd.DataFrame([dict(r) for r in fetch_all(sql)])
    if df.empty:
        return df
    if store_ids is not None:
        df = df[df["store_id"].isin(store_ids)]
    return df.reset_index(drop=True)


def load_income_frame(store_ids: Optional[list[int]] = None) -> pd.DataFrame:
    sql = f"""
        SELECT i.*, s.brand_name, s.store_name, s.business_type, s.store_code,
               (s.brand_name || '·' || s.store_name) AS store_label
        FROM income_daily i
        JOIN import_batches b ON b.batch_id = i.batch_id
        JOIN stores s ON s.store_id = i.store_id
        WHERE {_active_batch_filter()}
    """
    df = pd.DataFrame([dict(r) for r in fetch_all(sql)])
    if df.empty:
        return df
    if store_ids is not None:
        df = df[df["store_id"].isin(store_ids)]
    return df.reset_index(drop=True)


def load_remit_frame(store_ids: Optional[list[int]] = None) -> pd.DataFrame:
    sql = f"""
        SELECT r.*, s.brand_name, s.store_name, s.business_type, s.store_code,
               (s.brand_name || '·' || s.store_name) AS store_label
        FROM income_remittance r
        JOIN import_batches b ON b.batch_id = r.batch_id
        JOIN stores s ON s.store_id = r.store_id
        WHERE {_active_batch_filter()}
    """
    df = pd.DataFrame([dict(r) for r in fetch_all(sql)])
    if df.empty:
        return df
    if store_ids is not None:
        df = df[df["store_id"].isin(store_ids)]
    return df.reset_index(drop=True)


def load_batches_frame() -> pd.DataFrame:
    sql = f"""
        SELECT b.*, s.brand_name, s.store_name, s.business_type, s.store_code,
               (s.brand_name || '·' || s.store_name) AS store_label
        FROM import_batches b
        LEFT JOIN stores s ON s.store_id = b.store_id
        WHERE {_active_batch_filter()}
        ORDER BY b.batch_id DESC
    """
    return pd.DataFrame([dict(r) for r in fetch_all(sql)])


def filter_by_date(df: pd.DataFrame, start: Optional[str], end: Optional[str]) -> pd.DataFrame:
    if df.empty or "biz_date" not in df.columns:
        return df
    out = df.copy()
    if start:
        out = out[out["biz_date"].fillna("") >= start]
    if end:
        out = out[out["biz_date"].fillna("") <= end]
    return out.reset_index(drop=True)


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
    for frame in (expense, income, remit):
        if not frame.empty and "store_id" in frame.columns:
            stores |= set(frame["store_id"].dropna().unique().tolist())
    dates = []
    for frame in (expense, income, remit):
        if not frame.empty and "biz_date" in frame.columns:
            dates.extend([d for d in frame["biz_date"].dropna().tolist() if d])
    templates = (
        sorted(income["template_type"].dropna().unique().tolist()) if not income.empty else []
    )
    return {
        "store_count": len(stores),
        "expense_total": round(expense_total, 2),
        "registered_income_total": round(income_total, 2),
        "remittance_total": round(remit_total, 2),
        "balance_working_assumption": round(income_total - expense_total, 2),
        "coverage_start": min(dates) if dates else None,
        "coverage_end": max(dates) if dates else None,
        "income_templates": templates,
        "supports_order_metrics": False,
        "supports_gross_margin": False,
        "has_channel_breakdown": "fruit_channels" in templates,
        "has_sqb": "total_plus_sqb" in templates,
    }


def store_summary_table(
    expense: pd.DataFrame,
    income: pd.DataFrame,
    remit: pd.DataFrame,
) -> pd.DataFrame:
    rows = []
    labels = set()
    for df in (expense, income, remit):
        if not df.empty:
            labels |= set(df["store_label"].unique())
    for label in sorted(labels):
        e = expense[expense["store_label"] == label] if not expense.empty else expense
        i = income[income["store_label"] == label] if not income.empty else income
        r = remit[remit["store_label"] == label] if not remit.empty else remit
        btype = None
        templates = []
        if not i.empty:
            btype = i["business_type"].iloc[0]
            templates = sorted(i["template_type"].dropna().unique().tolist())
        elif not e.empty:
            btype = e["business_type"].iloc[0]
        inc_sum = float(i["amount_registered"].fillna(0).sum()) if not i.empty else 0.0
        exp_sum = float(e["amount"].fillna(0).sum()) if not e.empty else 0.0
        rem_sum = float(r["amount"].fillna(0).sum()) if not r.empty else 0.0
        rows.append(
            {
                "门店": label,
                "业态": btype,
                "收入模板": ",".join(templates) if templates else "-",
                "登记收入": round(inc_sum, 2),
                "公司回款": round(rem_sum, 2),
                "支出合计": round(exp_sum, 2),
            }
        )
    return pd.DataFrame(rows)


def channel_breakdown(income: pd.DataFrame) -> pd.DataFrame:
    """Only for fruit_channels rows; returns empty if unavailable."""
    if income.empty:
        return pd.DataFrame()
    fruit = income[income["template_type"] == "fruit_channels"].copy()
    if fruit.empty:
        return pd.DataFrame()
    data = {
        "美团": float(fruit["channel_meituan"].fillna(0).sum()),
        "淘宝": float(fruit["channel_taobao"].fillna(0).sum()),
        "京东": float(fruit["channel_jd"].fillna(0).sum()),
        "其他": float(fruit["channel_other"].fillna(0).sum()),
    }
    return pd.DataFrame({"渠道": list(data.keys()), "金额": list(data.values())})


def monthly_income(income: pd.DataFrame) -> pd.DataFrame:
    if income.empty:
        return pd.DataFrame()
    tmp = income.copy()
    tmp["month"] = tmp["biz_date"].astype(str).str.slice(0, 7)
    return (
        tmp.groupby(["month", "store_label"], as_index=False)["amount_registered"]
        .sum()
        .sort_values(["month", "store_label"])
    )


def quality_issue_summary(limit: int = 20) -> pd.DataFrame:
    rows = fetch_all(
        f"""
        SELECT q.severity, q.issue_code, q.message, q.sheet_name, q.source_row,
               b.source_filename, b.batch_id, b.imported_at
        FROM quality_issues q
        JOIN import_batches b ON b.batch_id = q.batch_id
        WHERE {_active_batch_filter()} AND q.severity IN ('error','warning')
        ORDER BY q.id DESC
        LIMIT ?
        """,
        (limit,),
    )
    return pd.DataFrame([dict(r) for r in rows])
