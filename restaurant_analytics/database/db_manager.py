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

DEMO_STORES = [
    ("fruit_east", "鲜切果坊", "东沙店", "果切"),
    ("noodle_plaza", "云起米线", "下沙店", "米线"),
    ("noodle_east", "云起米线", "东沙店", "米线"),
    ("noodle_golden", "云起米线", "金座店", "米线"),
]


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


def init_db(db_path: Optional[Path] = None) -> Path:
    path = resolve_db(db_path)
    schema_sql = SCHEMA.read_text(encoding="utf-8")
    with get_connection(path) as conn:
        conn.executescript(schema_sql)
        for code, brand, store, btype in DEMO_STORES:
            conn.execute(
                """
                INSERT OR IGNORE INTO stores(store_code, brand_name, store_name, business_type)
                VALUES (?, ?, ?, ?)
                """,
                (code, brand, store, btype),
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
