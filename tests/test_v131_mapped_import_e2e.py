# -*- coding: utf-8 -*-
"""End-to-end: divergent Excel → confirm mapping → import → provenance."""

from __future__ import annotations

from pathlib import Path

from restaurant_analytics.core.adapter_inspect import inspect_structure
from restaurant_analytics.core.import_service import confirm_import, preview_import, revoke_batch
from restaurant_analytics.core.mapping_service import find_template_by_signature, save_template
from restaurant_analytics.core.provenance_service import explain_fact_row
from restaurant_analytics.database.db_manager import fetch_all, init_db
from scripts.generate_adapter_fixtures import build_divergent_simple, build_missing_amount

ROOT = Path(__file__).resolve().parents[1]


def _confirm_all_fields(structure: dict, overrides: dict[tuple[str, str], str] | None = None):
    overrides = overrides or {}
    fields = []
    for sheet in structure["sheets"]:
        for col in sheet["columns"]:
            name = col["original_column_name"]
            key = (sheet["sheet_name"], name)
            std = overrides.get(key) or col.get("recommended_field")
            # income sheet second 备注 ignored
            status = "ignored" if std is None and name in {"", "(空列)"} else (
                "confirmed" if std else "ignored"
            )
            if key in overrides:
                std = overrides[key]
                status = "confirmed" if std != "ignore" else "ignored"
            elif col.get("recommended_field"):
                std = col["recommended_field"]
                status = "confirmed"
            else:
                # empty / unknown columns ignore
                status = "ignored"
                std = "ignore"
            fields.append(
                {
                    "source_sheet": sheet["sheet_name"],
                    "original_column_name": name,
                    "column_index": col["column_index"],
                    "sample_values": col.get("sample_values"),
                    "standard_field": std if status != "ignored" else "ignore",
                    "mapping_status": status,
                    "confidence": col.get("confidence"),
                }
            )
    return fields


def test_divergent_excel_mapped_import_and_reuse(tmp_path, monkeypatch):
    db = tmp_path / "e2e.db"
    monkeypatch.setattr("restaurant_analytics.database.db_manager.DEFAULT_DB", db)
    monkeypatch.setattr("restaurant_analytics.core.import_service.DEFAULT_DB", db)
    monkeypatch.setattr("restaurant_analytics.core.mapping_service.DEFAULT_DB", db) if False else None
    # mapping_service uses db_manager.DEFAULT_DB via fetch/execute — monkeypatch that
    monkeypatch.setattr("restaurant_analytics.database.db_manager.DEFAULT_DB", db)
    init_db(db)

    path = build_divergent_simple()
    structure = inspect_structure(path)
    overrides = {
        ("支出", "业务日期"): "biz_date",
        ("支出", "一级分类"): "category_l1",
        ("支出", "明细项目"): "category_l2",
        ("支出", "金额(元)"): "amount",
        ("支出", "说明"): "remark",
        ("收入", "营业日"): "biz_date",
        ("收入", "周几"): "weekday",
        ("收入", "当日营业额"): "amount",
        ("收入", "备注"): "remark",
        ("收入", "到账日期"): "remittance_date",
        ("收入", "回款类型"): "remittance_type",
        ("收入", "回款金额"): "remittance_amount",
    }
    # second 备注 on income - column index based
    fields = []
    for sheet in structure["sheets"]:
        for col in sheet["columns"]:
            name = col["original_column_name"]
            std = overrides.get((sheet["sheet_name"], name))
            # disambiguate duplicate 备注: first remark, later ignore if already set
            if sheet["sheet_name"] == "收入" and name == "备注" and col["column_index"] > 3:
                std = "ignore"
            if not std:
                std = "ignore"
            fields.append(
                {
                    "source_sheet": sheet["sheet_name"],
                    "original_column_name": name,
                    "column_index": col["column_index"],
                    "sample_values": col.get("sample_values"),
                    "standard_field": std,
                    "mapping_status": "confirmed" if std != "ignore" else "ignored",
                    "confidence": "high",
                }
            )

    tid = save_template(
        template_name="分歧列名_v1",
        header_signature=structure["workbook_signature"],
        fields=fields,
        store_code="noodle_plaza",
        confirmed=True,
    )
    assert tid > 0

    # auto find by signature
    found = find_template_by_signature(structure["workbook_signature"])
    assert found and found["template_id"] == tid

    preview = preview_import(path, store_code="noodle_plaza")
    assert preview["parser_mode"] == "mapped_template"
    assert preview["mapping_template_id"] == tid
    assert len(preview["parsed"]["expense_rows"]) > 0
    assert len(preview["parsed"]["income_rows"]) > 0
    assert preview["metrics"]["registered_income_total"] > 0

    result = confirm_import(
        path,
        store_code="noodle_plaza",
        import_strategy="append_new_period",
        mapping_template_id=tid,
    )
    assert result["batch_id"] > 0
    assert result.get("parser_version")

    exp = fetch_all("SELECT * FROM expense_lines WHERE batch_id=?", (result["batch_id"],))
    assert exp
    assert exp[0]["source_sheet"] == "支出"
    prov = explain_fact_row(
        batch_id=result["batch_id"],
        source_row=int(exp[0]["source_row"]),
        source_sheet=exp[0]["source_sheet"],
    )
    assert prov.get("mapping_template_id") == tid
    assert prov.get("source_filename")

    # second upload auto uses template (same file hash blocked) — revoke then reimport
    revoke_batch(result["batch_id"])
    again = confirm_import(path, store_code="noodle_plaza", import_strategy="replace_store_period")
    assert again["mapping_template_id"] == tid or preview_import(path)["mapping_template_id"] == tid


def test_missing_fields_blocks_mapped_import(tmp_path, monkeypatch):
    db = tmp_path / "miss.db"
    monkeypatch.setattr("restaurant_analytics.database.db_manager.DEFAULT_DB", db)
    monkeypatch.setattr("restaurant_analytics.core.import_service.DEFAULT_DB", db)
    init_db(db)
    path = build_missing_amount()
    structure = inspect_structure(path)
    fields = []
    for sheet in structure["sheets"]:
        for col in sheet["columns"]:
            fields.append(
                {
                    "source_sheet": sheet["sheet_name"],
                    "original_column_name": col["original_column_name"],
                    "column_index": col["column_index"],
                    "sample_values": col.get("sample_values"),
                    "standard_field": col.get("recommended_field") or "ignore",
                    "mapping_status": "confirmed" if col.get("recommended_field") else "ignored",
                    "confidence": "low",
                }
            )
    tid = save_template(
        template_name="缺字段",
        header_signature=structure["workbook_signature"],
        fields=fields,
        confirmed=True,
    )
    preview = preview_import(path, store_code="noodle_plaza", mapping_template_id=tid)
    assert any(i["issue_code"] == "mapping_required_missing" for i in preview["issues"])
    try:
        confirm_import(path, store_code="noodle_plaza", mapping_template_id=tid)
        assert False, "should block"
    except ValueError as exc:
        assert "阻断" in str(exc) or "错误" in str(exc)


def test_legacy_three_templates_still_work(tmp_path, monkeypatch):
    db = tmp_path / "legacy.db"
    monkeypatch.setattr("restaurant_analytics.database.db_manager.DEFAULT_DB", db)
    monkeypatch.setattr("restaurant_analytics.core.import_service.DEFAULT_DB", db)
    init_db(db)
    fruit = ROOT / "data" / "demo" / "demo_fruit_east_2026_11.xlsx"
    simple = ROOT / "data" / "demo" / "demo_noodle_plaza_2026_11.xlsx"
    sqb = ROOT / "data" / "demo" / "demo_noodle_east_2026_11.xlsx"
    for path, code in [
        (fruit, "fruit_east"),
        (simple, "noodle_plaza"),
        (sqb, "noodle_east"),
    ]:
        assert path.exists()
        r = confirm_import(path, store_code=code, force_legacy=True)
        assert r["batch_id"] > 0
