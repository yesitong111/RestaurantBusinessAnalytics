# -*- coding: utf-8 -*-
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Iterable, Optional

from restaurant_analytics.config import db_path as config_db_path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = Path(__file__).with_name("schema.sql")

# Backward-compatible alias used by tests via monkeypatch
DEFAULT_DB = config_db_path()

# Portfolio-safe display names (no real place names). store_name left blank on purpose.
DEMO_STORES = [
    ("fruit_east", "果切门店A", "", "果切"),
    ("noodle_plaza", "米线门店A", "", "米线"),
    ("noodle_east", "米线门店B", "", "米线"),
    ("noodle_golden", "米线门店C", "", "米线"),
]


def store_label_sql(alias: str = "s") -> str:
    """SQL expression for public store label without leaking empty '·'."""
    return (
        f"CASE WHEN IFNULL({alias}.store_name,'') = '' THEN {alias}.brand_name "
        f"ELSE ({alias}.brand_name || '·' || {alias}.store_name) END"
    )


def format_store_label(brand_name: Any, store_name: Any = "") -> str:
    """Python helper matching store_label_sql display rules."""
    brand = (str(brand_name) if brand_name is not None else "").strip()
    store = (str(store_name) if store_name is not None else "").strip()
    if not store:
        return brand
    return f"{brand}·{store}"


def resolve_db(db_path: Optional[Path] = None) -> Path:
    if db_path is not None:
        return Path(db_path)
    # re-read in case monkeypatch replaced DEFAULT_DB
    return Path(DEFAULT_DB) if DEFAULT_DB else config_db_path()


def get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    path = resolve_db(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return {r[1] for r in rows}


def _add_column_if_missing(conn: sqlite3.Connection, table: str, column: str, decl: str) -> None:
    if column not in _table_columns(conn, table):
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {decl}")


def migrate_v13(conn: sqlite3.Connection) -> None:
    """Backward-compatible column upgrades for V1.3 provenance & import strategy."""
    _add_column_if_missing(conn, "import_batches", "source_file_id", "INTEGER")
    _add_column_if_missing(conn, "import_batches", "mapping_template_id", "INTEGER")
    _add_column_if_missing(conn, "import_batches", "parser_version", "TEXT")
    _add_column_if_missing(conn, "import_batches", "import_strategy", "TEXT")
    _add_column_if_missing(conn, "import_batches", "error_count", "INTEGER DEFAULT 0")
    _add_column_if_missing(conn, "import_batches", "warning_count", "INTEGER DEFAULT 0")
    _add_column_if_missing(conn, "expense_lines", "source_sheet", "TEXT")
    _add_column_if_missing(conn, "income_daily", "source_sheet", "TEXT")
    _add_column_if_missing(conn, "income_remittance", "source_sheet", "TEXT")
    _add_column_if_missing(conn, "quality_issues", "normalized_value", "TEXT")
    _add_column_if_missing(conn, "quality_issues", "suggestion", "TEXT")
    _add_column_if_missing(conn, "quality_issues", "resolution_status", "TEXT DEFAULT 'open'")
    _add_column_if_missing(conn, "mapping_templates", "version", "INTEGER DEFAULT 1")
    _add_column_if_missing(conn, "mapping_templates", "parent_template_id", "INTEGER")

    catalog = [
        ("store_excel", "门店手工 Excel 台账", "ledger", "connected", "xlsx 上传/预览/确认", "当前主数据来源"),
        ("meituan_ops", "美团经营报表", "platform", "pending_export", "待合法导出文件", "未接入；勿伪造 API 状态"),
        ("meituan_flash", "美团闪购报表", "platform", "not_connected", "待合法导出文件", "未接入"),
        ("diianzhuoma", "点桌码堂食数据", "dine_in", "not_connected", "待合法导出文件", "未接入"),
        ("purchase_report", "采购专项报表", "supply", "not_connected", "可选", "可能与支出表重叠，需确认"),
    ]
    for row in catalog:
        conn.execute(
            """
            INSERT OR IGNORE INTO data_source_catalog
            (source_key, source_name, category, status, import_method, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            row,
        )


def init_db(db_path: Optional[Path] = None) -> Path:
    path = resolve_db(db_path)
    schema_sql = SCHEMA.read_text(encoding="utf-8")
    with get_connection(path) as conn:
        conn.executescript(schema_sql)
        migrate_v13(conn)
        for code, brand, store, btype in DEMO_STORES:
            conn.execute(
                """
                INSERT OR IGNORE INTO stores(store_code, brand_name, store_name, business_type)
                VALUES (?, ?, ?, ?)
                """,
                (code, brand, store, btype),
            )
            # Keep portfolio-safe display names in sync for existing DBs
            conn.execute(
                """
                UPDATE stores
                SET brand_name = ?, store_name = ?, business_type = ?
                WHERE store_code = ?
                """,
                (brand, store, btype, code),
            )
        conn.commit()
    return path


def fetch_all(sql: str, params: Iterable[Any] = (), db_path: Optional[Path] = None) -> list[sqlite3.Row]:
    with get_connection(db_path) as conn:
        return list(conn.execute(sql, tuple(params)))


def execute(sql: str, params: Iterable[Any] = (), db_path: Optional[Path] = None) -> int:
    with get_connection(db_path) as conn:
        cur = conn.execute(sql, tuple(params))
        conn.commit()
        return cur.lastrowid or cur.rowcount


def executemany(sql: str, rows: list[tuple], db_path: Optional[Path] = None) -> None:
    with get_connection(db_path) as conn:
        conn.executemany(sql, rows)
        conn.commit()
