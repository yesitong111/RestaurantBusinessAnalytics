# -*- coding: utf-8 -*-
from pathlib import Path

from restaurant_analytics.core.adapter_inspect import inspect_structure
from restaurant_analytics.core.data_validator import summarize_issue_levels, validate_parsed
from restaurant_analytics.core.import_service import confirm_import, preview_import, revoke_batch
from restaurant_analytics.core.mapping_service import save_template
from restaurant_analytics.database.db_manager import fetch_all, init_db


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data" / "test_ledgers" / "测试_果切门店A_2026年11月.xlsx"
DEMO = ROOT / "data" / "demo" / "demo_fruit_east_2026_11.xlsx"


def _path():
    return SAMPLE if SAMPLE.exists() else DEMO


def test_adapter_inspect_keeps_original_headers_and_requires_confirm():
    structure = inspect_structure(_path())
    assert structure["sheets"]
    expense = next(s for s in structure["sheets"] if s["sheet_name"] == "支出")
    assert "日期" in expense["headers"]
    for col in expense["columns"]:
        assert col["needs_confirm"] is True
        assert "original_column_name" in col


def test_date_fill_is_assumption_not_error(tmp_path, monkeypatch):
    db = tmp_path / "q.db"
    monkeypatch.setattr("restaurant_analytics.database.db_manager.DEFAULT_DB", db)
    monkeypatch.setattr("restaurant_analytics.core.import_service.DEFAULT_DB", db)
    init_db(db)
    preview = preview_import(_path(), store_code="fruit_east")
    levels = summarize_issue_levels(preview["issues"])
    assert levels.get("error", 0) == 0
    # forward-fill should be assumption if present
    filled = [i for i in preview["issues"] if i["issue_code"] == "date_forward_filled"]
    assert filled
    assert all(i["severity"] == "assumption" for i in filled)


def test_mapping_template_save_requires_confirm_for_confirmed_flag(tmp_path, monkeypatch):
    db = tmp_path / "m.db"
    monkeypatch.setattr("restaurant_analytics.database.db_manager.DEFAULT_DB", db)
    init_db(db)
    fields = [
        {
            "source_sheet": "支出",
            "original_column_name": "日期",
            "column_index": 0,
            "sample_values": ["2026-11-01"],
            "standard_field": "biz_date",
            "mapping_status": "pending",
            "confidence": "high",
        }
    ]
    try:
        save_template(
            template_name="t",
            header_signature="sig",
            fields=fields,
            confirmed=True,
        )
        assert False, "should reject pending fields when confirmed=True"
    except ValueError:
        pass
    fields[0]["mapping_status"] = "confirmed"
    tid = save_template(template_name="t2", header_signature="sig2", fields=fields, confirmed=True)
    assert tid > 0


def test_replace_strategy_prevents_double_count(tmp_path, monkeypatch):
    db = tmp_path / "r.db"
    monkeypatch.setattr("restaurant_analytics.database.db_manager.DEFAULT_DB", db)
    monkeypatch.setattr("restaurant_analytics.core.import_service.DEFAULT_DB", db)
    init_db(db)
    p = _path()
    first = confirm_import(p, store_code="fruit_east", import_strategy="append_new_period")
    assert first["batch_id"] > 0
    # same file hash should still block
    try:
        confirm_import(p, store_code="fruit_east", import_strategy="replace_store_period")
        assert False, "same hash must block"
    except ValueError as exc:
        assert "相同文件" in str(exc) or "已导入" in str(exc)
    revoke_batch(first["batch_id"])
    second = confirm_import(p, store_code="fruit_east", import_strategy="replace_store_period")
    imported = fetch_all("SELECT COUNT(*) AS c FROM import_batches WHERE status='imported'")[0]["c"]
    assert imported == 1
    assert second["batch_id"] != first["batch_id"]
