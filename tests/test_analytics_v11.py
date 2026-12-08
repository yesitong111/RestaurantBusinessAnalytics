# -*- coding: utf-8 -*-
from pathlib import Path

import pandas as pd

from restaurant_analytics.core.analytics import (
    channel_breakdown,
    kpi_snapshot,
    load_expense_frame,
    load_income_frame,
    load_remit_frame,
    store_summary_table,
)
from restaurant_analytics.core.import_service import confirm_import, revoke_batch
from restaurant_analytics.core.excel_reader import read_sheet_matrix
from restaurant_analytics.database.db_manager import init_db

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "data" / "demo"


def test_fruit_income_matches_demo_channels(tmp_path, monkeypatch):
    db = tmp_path / "a.db"
    monkeypatch.setattr("restaurant_analytics.database.db_manager.DEFAULT_DB", db)
    monkeypatch.setattr("restaurant_analytics.core.import_service.DEFAULT_DB", db)
    init_db(db)

    path = DEMO / "demo_fruit_east_2026_11.xlsx"
    result = confirm_import(path, store_code="fruit_east")
    income = load_income_frame()
    assert not income.empty
    assert set(income["template_type"].unique()) == {"fruit_channels"}

    # Recompute from workbook raw for spot check on first data rows
    raw = read_sheet_matrix(path, "收入")
    # row index 2 = first data row
    mt, tb, jd, other = raw.iloc[2, 2:6].tolist()
    expected = float(pd.to_numeric(mt, errors="coerce") or 0)
    expected += float(pd.to_numeric(tb, errors="coerce") or 0)
    expected += float(pd.to_numeric(jd, errors="coerce") or 0)
    if pd.notna(other):
        expected += float(pd.to_numeric(other, errors="coerce") or 0)
    first = income.sort_values("biz_date").iloc[0]
    assert abs(first["amount_registered"] - expected) < 0.01

    channels = channel_breakdown(income)
    assert not channels.empty
    assert channels["金额"].sum() > 0

    rem = load_remit_frame()
    kpi = kpi_snapshot(load_expense_frame(), income, rem)
    # remittance must stay separate field
    assert "remittance_total" in kpi
    assert kpi["registered_income_total"] >= 0
    revoke_batch(result["batch_id"])


def test_store_summary_keeps_business_type(tmp_path, monkeypatch):
    db = tmp_path / "b.db"
    monkeypatch.setattr("restaurant_analytics.database.db_manager.DEFAULT_DB", db)
    monkeypatch.setattr("restaurant_analytics.core.import_service.DEFAULT_DB", db)
    init_db(db)
    confirm_import(DEMO / "demo_fruit_east_2026_11.xlsx", store_code="fruit_east")
    confirm_import(DEMO / "demo_noodle_east_2026_11.xlsx", store_code="noodle_east")
    summary = store_summary_table(load_expense_frame(), load_income_frame(), load_remit_frame())
    types = set(summary["业态"].dropna().unique())
    assert "果切" in types
    assert "米线" in types
    # two east stores remain distinct labels
    assert summary["门店"].nunique() == 2
