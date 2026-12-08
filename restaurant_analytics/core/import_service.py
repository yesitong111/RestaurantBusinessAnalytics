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
from restaurant_analytics.core.adapter_inspect import inspect_structure
from restaurant_analytics.core.data_mapper import parse_workbook as parse_workbook_legacy
from restaurant_analytics.core.data_validator import (
    has_blocking_errors,
    summarize_issue_levels,
    validate_parsed,
)
from restaurant_analytics.core.excel_reader import inspect_workbook
from restaurant_analytics.core.mapped_parser import parse_workbook_with_template
from restaurant_analytics.core.mapping_service import find_template_by_signature, get_template
from restaurant_analytics.config import is_demo_mode, upload_dir
from restaurant_analytics.database.db_manager import (
    DEFAULT_DB,
    execute,
    executemany,
    fetch_all,
    get_connection,
    store_label_sql,
    init_db,
)

ROOT = Path(__file__).resolve().parents[2]
PARSER_VERSION = "v1.3.0"

# append_new_period | replace_store_period | cancel
ImportStrategy = str


def upsert_source_file(filename: str, sha256: str, stored_path: str, size_bytes: int) -> int:
    init_db()
    existing = fetch_all("SELECT source_file_id FROM source_files WHERE file_sha256 = ?", (sha256,))
    if existing:
        execute(
            "UPDATE source_files SET last_seen_at = datetime('now','localtime'), stored_path = ?, original_filename = ? WHERE file_sha256 = ?",
            (stored_path, filename, sha256),
        )
        return int(existing[0]["source_file_id"])
    return int(
        execute(
            """
            INSERT INTO source_files(file_sha256, original_filename, stored_path, size_bytes)
            VALUES (?, ?, ?, ?)
            """,
            (sha256, filename, stored_path, size_bytes),
        )
    )


def resolve_parse(
    path: Path,
    mapping_template_id: Optional[int] = None,
    prefer_mapped: bool = True,
) -> dict[str, Any]:
    """Parse workbook: confirmed mapping template first, else legacy three-template mapper."""
    init_db()
    path = Path(path)
    template = None
    if mapping_template_id:
        template = get_template(int(mapping_template_id))
        if not template or not template.get("confirmed"):
            raise ValueError("指定的映射模板不存在或尚未确认，不能用于正式解析。")
    elif prefer_mapped:
        structure = inspect_structure(path)
        template = find_template_by_signature(structure.get("workbook_signature", ""))

    if template and template.get("confirmed"):
        parsed = parse_workbook_with_template(path, template)
        if parsed.get("mapping_missing_fields"):
            # still return parsed shell with issues; caller validates
            parsed["income_template"] = parsed.get("income_template") or "unknown"
        return parsed

    parsed = parse_workbook_legacy(path)
    parsed["parser_mode"] = "legacy_template"
    parsed["mapping_template_id"] = None
    parsed["mapping_missing_fields"] = []
    parsed["mapping_warnings"] = []
    return parsed


def preview_import(
    path: Path,
    store_code: Optional[str] = None,
    mapping_template_id: Optional[int] = None,
    force_legacy: bool = False,
) -> dict[str, Any]:
    init_db()
    path = Path(path)
    info = inspect_workbook(path)
    parsed = resolve_parse(
        path,
        mapping_template_id=mapping_template_id,
        prefer_mapped=not force_legacy,
    )
    parsed["expense_rows"] = clean_expense_rows(parsed["expense_rows"])
    parsed["income_rows"] = clean_income_rows(parsed["income_rows"])
    parsed["remit_rows"] = clean_remit_rows(parsed["remit_rows"])
    issues = validate_parsed(parsed)
    # mapping gaps as blocking errors
    for msg in parsed.get("mapping_missing_fields") or []:
        issues.append(
            {
                "sheet_name": "映射",
                "source_row": None,
                "field_name": "mapping",
                "severity": "error",
                "issue_code": "mapping_required_missing",
                "message": msg,
                "raw_value": None,
                "normalized_value": None,
                "suggestion": "请到数据适配中心确认必要字段后保存模板，再导入。",
                "resolution_status": "open",
            }
        )
    for msg in parsed.get("mapping_warnings") or []:
        issues.append(
            {
                "sheet_name": "映射",
                "source_row": None,
                "field_name": "mapping",
                "severity": "info",
                "issue_code": "mapping_unconfirmed_skipped",
                "message": msg,
                "raw_value": None,
                "normalized_value": None,
                "suggestion": "未确认字段已跳过，不进入正式 KPI。",
                "resolution_status": "open",
            }
        )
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

    content_changed = []
    same_name = fetch_all(
        """
        SELECT batch_id, file_sha256, source_filename, status, imported_at
        FROM import_batches
        WHERE source_filename = ? AND status = 'imported'
        ORDER BY batch_id DESC
        """,
        (info.filename,),
    )
    for row in same_name:
        if row["file_sha256"] != info.sha256:
            content_changed.append(dict(row))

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
        "content_changed_batches": content_changed,
        "parser_mode": parsed.get("parser_mode"),
        "mapping_template_id": parsed.get("mapping_template_id"),
        "mapping_template_name": parsed.get("mapping_template_name"),
        "mapping_template_version": parsed.get("mapping_template_version"),
    }


def confirm_import(
    path: Path,
    store_code: str,
    replace_same_period: bool = False,
    import_strategy: str = "append_new_period",
    allow_blocking_errors: bool = False,
    mapping_template_id: Optional[int] = None,
    force_legacy: bool = False,
) -> dict[str, Any]:
    init_db()
    path = Path(path)
    if import_strategy == "cancel":
        raise ValueError("已选择取消导入")

    # backward compatible flag
    if replace_same_period:
        import_strategy = "replace_store_period"

    preview = preview_import(
        path,
        store_code=store_code,
        mapping_template_id=mapping_template_id,
        force_legacy=force_legacy,
    )
    # auto-bind template id from parse if not passed
    mapping_template_id = mapping_template_id or preview.get("mapping_template_id")
    if not preview["store"]:
        raise ValueError(f"未知门店代码: {store_code}")

    store_id = preview["store"]["store_id"]
    parsed = preview["parsed"]
    info = preview["info"]
    levels = summarize_issue_levels(preview["issues"])
    preview["issue_levels"] = levels

    if has_blocking_errors(preview["issues"]) and not allow_blocking_errors:
        raise ValueError(
            f"存在 {levels.get('error', 0)} 条阻断级错误，默认不能进入正式统计。"
            "请先在数据质量/适配中心处理，或显式勾选强制导入（不推荐）。"
        )

    # duplicate file hash hard-stop unless already revoked
    if preview["duplicate_batches"]:
        active = [b for b in preview["duplicate_batches"] if b["status"] == "imported"]
        if active:
            raise ValueError(
                f"相同文件已导入（batch_id={active[0]['batch_id']}）。"
                "若内容已修正请先撤销旧批次，或使用「替换同店同期间」策略。"
            )

    # same store+period duplicate check for append strategy
    if import_strategy == "append_new_period" and parsed.get("period_label"):
        period_hits = fetch_all(
            """
            SELECT batch_id, source_filename FROM import_batches
            WHERE store_id = ? AND period_label = ? AND status = 'imported'
            """,
            (store_id, parsed["period_label"]),
        )
        if period_hits:
            raise ValueError(
                f"门店已有 {parsed['period_label']} 导入批次（batch_id={period_hits[0]['batch_id']}）。"
                "为避免金额重复累计，请改用「替换同店同期间」，或先撤销旧批次。"
            )

    if import_strategy == "replace_store_period" and parsed.get("period_label"):
        old = fetch_all(
            """
            SELECT batch_id FROM import_batches
            WHERE store_id = ? AND period_label = ? AND status = 'imported'
            """,
            (store_id, parsed["period_label"]),
        )
        for row in old:
            revoke_batch(row["batch_id"])
            execute(
                "INSERT INTO operation_logs(action, batch_id, detail) VALUES (?, ?, ?)",
                (
                    "replace_prepare",
                    row["batch_id"],
                    f"revoked before replace for period={parsed.get('period_label')}",
                ),
            )

    uploads = upload_dir()
    uploads.mkdir(parents=True, exist_ok=True)
    stored = uploads / f"{info['sha256'][:16]}_{info['filename']}"
    if path.resolve() != stored.resolve():
        shutil.copy2(path, stored)

    source_file_id = upsert_source_file(
        info["filename"], info["sha256"], str(stored), int(info["size_bytes"])
    )

    row_count = (
        len(parsed["expense_rows"]) + len(parsed["income_rows"]) + len(parsed["remit_rows"])
    )
    # issue_count keeps total; error/warning separated for UI
    issue_count = levels.get("error", 0) + levels.get("warning", 0)

    batch_id = execute(
        """
        INSERT INTO import_batches(
            source_filename, file_sha256, stored_path, sheet_names, data_type,
            store_id, period_label, coverage_start, coverage_end,
            row_count, issue_count, status, notes,
            source_file_id, mapping_template_id, parser_version, import_strategy,
            error_count, warning_count
        ) VALUES (?, ?, ?, ?, 'monthly_ledger', ?, ?, ?, ?, ?, ?, 'imported', ?, ?, ?, ?, ?, ?, ?)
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
            source_file_id,
            mapping_template_id,
            PARSER_VERSION,
            import_strategy,
            levels.get("error", 0),
            levels.get("warning", 0),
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
            r.get("source_sheet") or "支出",
        )
        for r in parsed["expense_rows"]
    ]
    executemany(
        """
        INSERT INTO expense_lines(
            batch_id, store_id, biz_date, date_filled, category_l1, category_l2,
            amount, remark, source_row, source_sheet
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
            r.get("source_sheet") or "收入",
        )
        for r in parsed["income_rows"]
    ]
    executemany(
        """
        INSERT INTO income_daily(
            batch_id, store_id, biz_date, weekday, template_type, amount_main, amount_sqb,
            channel_meituan, channel_taobao, channel_jd, channel_other,
            amount_registered, remark, source_row, source_sheet
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
            r.get("source_sheet") or "收入",
        )
        for r in parsed["remit_rows"]
    ]
    executemany(
        """
        INSERT INTO income_remittance(
            batch_id, store_id, biz_date, remittance_type, amount, remark, source_row, source_sheet
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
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
            i.get("normalized_value"),
            i.get("suggestion"),
            i.get("resolution_status") or "open",
        )
        for i in preview["issues"]
    ]
    executemany(
        """
        INSERT INTO quality_issues(
            batch_id, sheet_name, source_row, field_name, severity, issue_code, message,
            raw_value, normalized_value, suggestion, resolution_status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        issue_params,
    )

    execute(
        "INSERT INTO operation_logs(action, batch_id, detail) VALUES (?, ?, ?)",
        (
            "import",
            batch_id,
            f"{info['filename']}; strategy={import_strategy}; parser={PARSER_VERSION}",
        ),
    )
    return {
        "batch_id": batch_id,
        "metrics": preview["metrics"],
        "issue_count": issue_count,
        "issue_levels": levels,
        "import_strategy": import_strategy,
        "parser_version": PARSER_VERSION,
        "source_file_id": source_file_id,
        "mapping_template_id": mapping_template_id,
        "parser_mode": preview.get("parser_mode"),
    }


def batch_impact(batch_id: int) -> dict[str, Any]:
    init_db()
    rows = fetch_all(
        """
        SELECT b.*, s.brand_name, s.store_name,
               """
        + store_label_sql("s")
        + """ AS store_label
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
               """
        + store_label_sql("s")
        + """ AS store_label
        FROM import_batches b
        LEFT JOIN stores s ON s.store_id = b.store_id
        ORDER BY b.batch_id DESC
        """
    )
    return [dict(r) for r in rows]


def seed_demo_imports(*, force: bool = False) -> list[dict[str, Any]]:
    """Import showcase ledgers only in demo mode.

    By default skips when imported batches already exist.
    Set force=True to re-import after clearing is handled by caller.
    """
    if not is_demo_mode():
        return []
    init_db()
    existing = fetch_all("SELECT COUNT(*) AS c FROM import_batches WHERE status = 'imported'")
    if existing and existing[0]["c"] > 0 and not force:
        return []

    # Prefer dedicated test_ledgers; fall back to data/demo English names
    test_dir = ROOT / "data" / "test_ledgers"
    demo_dir = ROOT / "data" / "demo"
    mapping = [
        ("测试_果切门店A_2026年11月.xlsx", "demo_fruit_east_2026_11.xlsx", "fruit_east"),
        ("测试_米线门店A_2026年10月.xlsx", "demo_noodle_plaza_2026_10.xlsx", "noodle_plaza"),
        ("测试_米线门店A_2026年11月.xlsx", "demo_noodle_plaza_2026_11.xlsx", "noodle_plaza"),
        ("测试_米线门店B_2026年11月.xlsx", "demo_noodle_east_2026_11.xlsx", "noodle_east"),
        ("测试_米线门店C_2026年10月.xlsx", "demo_noodle_golden_2026_10.xlsx", "noodle_golden"),
        ("测试_米线门店C_2026年11月.xlsx", "demo_noodle_golden_2026_11.xlsx", "noodle_golden"),
    ]
    results = []
    for zh_name, en_name, code in mapping:
        path = test_dir / zh_name
        if not path.exists():
            path = demo_dir / en_name
        if path.exists():
            results.append(confirm_import(path, store_code=code))
    return results


def ensure_demo_showcase_data() -> list[dict[str, Any]]:
    """Auto-load showcase data when demo DB is empty (startup helper)."""
    return seed_demo_imports(force=False)

