# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any, Optional

from restaurant_analytics.core.calculation import summarize_batch_metrics
from restaurant_analytics.core.data_cleaner import (
    clean_expense_rows,
    clean_income_rows,
    clean_remit_rows,
)
from restaurant_analytics.core.data_mapper import parse_workbook
from restaurant_analytics.core.data_validator import validate_parsed
from restaurant_analytics.core.excel_reader import inspect_workbook
from restaurant_analytics.config import is_demo_mode, upload_dir
from restaurant_analytics.database.db_manager import (
    DEFAULT_DB,
    execute,
    executemany,
    fetch_all,
    get_connection,
    init_db,
)

ROOT = Path(__file__).resolve().parents[2]


def preview_import(path: Path, store_code: Optional[str] = None) -> dict[str, Any]:
    init_db()
    path = Path(path)
    info = inspect_workbook(path)
    parsed = parse_workbook(path)
    parsed["expense_rows"] = clean_expense_rows(parsed["expense_rows"])
    parsed["income_rows"] = clean_income_rows(parsed["income_rows"])
    parsed["remit_rows"] = clean_remit_rows(parsed["remit_rows"])
    issues = validate_parsed(parsed)
    metrics = summarize_batch_metrics(
        parsed["expense_rows"], parsed["income_rows"], parsed["remit_rows"]
    )

    code = store_code or parsed.get("store_code_guess")
    store = None
    if code:
        rows = fetch_all("SELECT * FROM stores WHERE store_code = ?", (code,))
        store = dict(rows[0]) if rows else None

    duplicates = fetch_all(
        """
        SELECT batch_id, source_filename, status, imported_at, row_count
        FROM import_batches
        WHERE file_sha256 = ? AND status != 'revoked'
        ORDER BY batch_id DESC
        """,
        (info.sha256,),
    )

    return {
        "info": {
            "filename": info.filename,
            "size_bytes": info.size_bytes,
            "sha256": info.sha256,
            "sheet_names": info.sheet_names,
            "formula_count": sum(len(v) for v in info.formulas_by_sheet.values()),
        },
        "store": store,
        "store_code_guess": code,
        "parsed": parsed,
        "issues": issues,
        "metrics": metrics,
        "duplicate_batches": [dict(r) for r in duplicates],
    }


def confirm_import(
    path: Path,
    store_code: str,
    replace_same_period: bool = False,
) -> dict[str, Any]:
    init_db()
    path = Path(path)
    preview = preview_import(path, store_code=store_code)
    if not preview["store"]:
        raise ValueError(f"未知门店代码: {store_code}")

    store_id = preview["store"]["store_id"]
    parsed = preview["parsed"]
    info = preview["info"]

    # duplicate file hash hard-stop unless already revoked
    if preview["duplicate_batches"]:
        active = [b for b in preview["duplicate_batches"] if b["status"] == "imported"]
        if active:
            raise ValueError(
                f"相同文件已导入（batch_id={active[0]['batch_id']}）。如需重导请先撤销旧批次。"
            )

    if replace_same_period and parsed.get("period_label"):
        old = fetch_all(
            """
            SELECT batch_id FROM import_batches
            WHERE store_id = ? AND period_label = ? AND status = 'imported'
            """,
            (store_id, parsed["period_label"]),
        )
        for row in old:
            revoke_batch(row["batch_id"])

    uploads = upload_dir()
    uploads.mkdir(parents=True, exist_ok=True)
    stored = uploads / f"{info['sha256'][:16]}_{info['filename']}"
    if path.resolve() != stored.resolve():
        shutil.copy2(path, stored)

    row_count = (
        len(parsed["expense_rows"]) + len(parsed["income_rows"]) + len(parsed["remit_rows"])
    )
    issue_count = len(preview["issues"])

    batch_id = execute(
        """
        INSERT INTO import_batches(
            source_filename, file_sha256, stored_path, sheet_names, data_type,
            store_id, period_label, coverage_start, coverage_end,
            row_count, issue_count, status, notes
        ) VALUES (?, ?, ?, ?, 'monthly_ledger', ?, ?, ?, ?, ?, ?, 'imported', ?)
        """,
        (
            info["filename"],
            info["sha256"],
            str(stored),
            json.dumps(info["sheet_names"], ensure_ascii=False),
            store_id,
            parsed.get("period_label"),
            parsed.get("coverage_start"),
            parsed.get("coverage_end"),
            row_count,
            issue_count,
            json.dumps(preview["metrics"], ensure_ascii=False),
        ),
    )

    expense_params = [
        (
            batch_id,
            store_id,
            r.get("biz_date"),
            r.get("date_filled", 0),
            r.get("category_l1"),
            r.get("category_l2"),
            r.get("amount"),
            r.get("remark"),
            r.get("source_row"),
        )
        for r in parsed["expense_rows"]
    ]
    executemany(
        """
        INSERT INTO expense_lines(
            batch_id, store_id, biz_date, date_filled, category_l1, category_l2,
            amount, remark, source_row
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        expense_params,
    )

    income_params = [
        (
            batch_id,
            store_id,
            r.get("biz_date"),
            r.get("weekday"),
            r.get("template_type"),
            r.get("amount_main"),
            r.get("amount_sqb"),
            r.get("channel_meituan"),
            r.get("channel_taobao"),
            r.get("channel_jd"),
            r.get("channel_other"),
            r.get("amount_registered"),
            r.get("remark"),
            r.get("source_row"),
        )
        for r in parsed["income_rows"]
    ]
    executemany(
        """
        INSERT INTO income_daily(
            batch_id, store_id, biz_date, weekday, template_type, amount_main, amount_sqb,
            channel_meituan, channel_taobao, channel_jd, channel_other,
            amount_registered, remark, source_row
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        income_params,
    )

    remit_params = [
        (
            batch_id,
            store_id,
            r.get("biz_date"),
            r.get("remittance_type"),
            r.get("amount"),
            r.get("remark"),
            r.get("source_row"),
        )
        for r in parsed["remit_rows"]
    ]
    executemany(
        """
        INSERT INTO income_remittance(
            batch_id, store_id, biz_date, remittance_type, amount, remark, source_row
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        remit_params,
    )

    issue_params = [
        (
            batch_id,
            i.get("sheet_name"),
            i.get("source_row"),
            i.get("field_name"),
            i.get("severity"),
            i.get("issue_code"),
            i.get("message"),
            i.get("raw_value"),
        )
        for i in preview["issues"]
    ]
    executemany(
        """
        INSERT INTO quality_issues(
            batch_id, sheet_name, source_row, field_name, severity, issue_code, message, raw_value
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        issue_params,
    )

    execute(
        "INSERT INTO operation_logs(action, batch_id, detail) VALUES (?, ?, ?)",
        ("import", batch_id, info["filename"]),
    )
    return {"batch_id": batch_id, "metrics": preview["metrics"], "issue_count": issue_count}


def batch_impact(batch_id: int) -> dict[str, Any]:
    init_db()
    rows = fetch_all(
        """
        SELECT b.*, s.brand_name, s.store_name,
               (s.brand_name || '·' || s.store_name) AS store_label
        FROM import_batches b
        LEFT JOIN stores s ON s.store_id = b.store_id
        WHERE b.batch_id = ?
        """,
        (batch_id,),
    )
    if not rows:
        return {}
    b = dict(rows[0])
    exp_n = fetch_all("SELECT COUNT(*) AS c FROM expense_lines WHERE batch_id=?", (batch_id,))[0]["c"]
    inc_n = fetch_all("SELECT COUNT(*) AS c FROM income_daily WHERE batch_id=?", (batch_id,))[0]["c"]
    rem_n = fetch_all(
        "SELECT COUNT(*) AS c FROM income_remittance WHERE batch_id=?", (batch_id,)
    )[0]["c"]
    b["expense_rows"] = exp_n
    b["income_rows"] = inc_n
    b["remit_rows"] = rem_n
    b["total_fact_rows"] = exp_n + inc_n + rem_n
    return b


def revoke_batch(batch_id: int) -> None:
    impact = batch_impact(batch_id)
    with get_connection(DEFAULT_DB) as conn:
        conn.execute(
            "UPDATE import_batches SET status = 'revoked' WHERE batch_id = ?",
            (batch_id,),
        )
        conn.execute(
            "INSERT INTO operation_logs(action, batch_id, detail) VALUES (?, ?, ?)",
            (
                "revoke_batch",
                batch_id,
                json.dumps(
                    {
                        "store_label": impact.get("store_label"),
                        "coverage_start": impact.get("coverage_start"),
                        "coverage_end": impact.get("coverage_end"),
                        "total_fact_rows": impact.get("total_fact_rows"),
                        "source_filename": impact.get("source_filename"),
                    },
                    ensure_ascii=False,
                ),
            ),
        )
        conn.commit()


def list_batches() -> list[dict[str, Any]]:
    init_db()
    rows = fetch_all(
        """
        SELECT b.*, s.brand_name, s.store_name, s.store_code,
               (s.brand_name || '·' || s.store_name) AS store_label
        FROM import_batches b
        LEFT JOIN stores s ON s.store_id = b.store_id
        ORDER BY b.batch_id DESC
        """
    )
    return [dict(r) for r in rows]


def seed_demo_imports() -> list[dict[str, Any]]:
    """Import demo workbooks only in demo mode, and only if DB has no imported batches."""
    if not is_demo_mode():
        return []
    init_db()
    existing = fetch_all("SELECT COUNT(*) AS c FROM import_batches WHERE status = 'imported'")
    if existing and existing[0]["c"] > 0:
        return []

    demo_dir = ROOT / "data" / "demo"
    mapping = {
        "demo_fruit_east_2026_11.xlsx": "fruit_east",
        "demo_noodle_plaza_2026_10.xlsx": "noodle_plaza",
        "demo_noodle_plaza_2026_11.xlsx": "noodle_plaza",
        "demo_noodle_east_2026_11.xlsx": "noodle_east",
        "demo_noodle_golden_2026_10.xlsx": "noodle_golden",
        "demo_noodle_golden_2026_11.xlsx": "noodle_golden",
    }
    results = []
    for name, code in mapping.items():
        path = demo_dir / name
        if path.exists():
            results.append(confirm_import(path, store_code=code))
    return results

