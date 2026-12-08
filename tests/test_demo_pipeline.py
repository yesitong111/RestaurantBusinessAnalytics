# -*- coding: utf-8 -*-
from pathlib import Path

from restaurant_analytics.core.excel_reader import detect_income_template, inspect_workbook, read_sheet_matrix
from restaurant_analytics.core.import_service import confirm_import, preview_import, revoke_batch
from restaurant_analytics.database.db_manager import DEFAULT_DB, fetch_all, init_db

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "data" / "demo"


def test_demo_files_exist():
    files = list(DEMO.glob("demo_*.xlsx"))
    assert len(files) >= 4


def test_income_template_detection():
    fruit = DEMO / "demo_fruit_east_2026_11.xlsx"
    simple = DEMO / "demo_noodle_plaza_2026_11.xlsx"
    sqb = DEMO / "demo_noodle_east_2026_11.xlsx"
    assert detect_income_template(read_sheet_matrix(fruit, "收入")) == "fruit_channels"
    assert detect_income_template(read_sheet_matrix(simple, "收入")) == "simple_total"
    assert detect_income_template(read_sheet_matrix(sqb, "收入")) == "total_plus_sqb"


def test_inspect_has_formulas():
    path = DEMO / "demo_fruit_east_2026_11.xlsx"
    info = inspect_workbook(path)
    assert "支出" in info.sheet_names
    assert sum(len(v) for v in info.formulas_by_sheet.values()) > 0


def test_import_and_duplicate_guard(tmp_path, monkeypatch):
    db = tmp_path / "test.db"
    monkeypatch.setattr("restaurant_analytics.database.db_manager.DEFAULT_DB", db)
    monkeypatch.setattr("restaurant_analytics.core.import_service.DEFAULT_DB", db)
    init_db(db)

    path = DEMO / "demo_noodle_plaza_2026_10.xlsx"
    preview = preview_import(path, store_code="noodle_plaza")
    assert preview["metrics"]["expense_total"] > 0
    assert preview["metrics"]["registered_income_total"] > 0

    result = confirm_import(path, store_code="noodle_plaza")
    assert result["batch_id"] > 0

    batches = fetch_all("SELECT * FROM import_batches WHERE status='imported'")
    assert len(batches) == 1

    try:
        confirm_import(path, store_code="noodle_plaza")
        raised = False
    except ValueError:
        raised = True
    assert raised

    revoke_batch(result["batch_id"])
    batches2 = fetch_all("SELECT * FROM import_batches WHERE status='imported'")
    assert len(batches2) == 0
