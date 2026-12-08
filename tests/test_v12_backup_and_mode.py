# -*- coding: utf-8 -*-
import sqlite3
from pathlib import Path

from restaurant_analytics.config import MODE_DEMO, MODE_LOCAL, get_data_mode, is_demo_mode
from restaurant_analytics.core.backup_service import create_backup, restore_backup
from restaurant_analytics.core.import_service import confirm_import, revoke_batch, seed_demo_imports
from restaurant_analytics.database.db_manager import fetch_all, init_db


def test_default_mode_is_demo(monkeypatch):
    monkeypatch.delenv("RBA_DATA_MODE", raising=False)
    assert get_data_mode() == MODE_DEMO
    assert is_demo_mode() is True


def test_local_mode_blocks_demo_seed(monkeypatch, tmp_path):
    monkeypatch.setenv("RBA_DATA_MODE", MODE_LOCAL)
    db = tmp_path / "local.db"
    monkeypatch.setattr("restaurant_analytics.database.db_manager.DEFAULT_DB", db)
    monkeypatch.setattr("restaurant_analytics.core.import_service.DEFAULT_DB", db)
    init_db(db)
    assert seed_demo_imports() == []


def _count_imported(db_file: Path) -> int:
    conn = sqlite3.connect(db_file)
    try:
        cur = conn.execute("SELECT COUNT(*) FROM import_batches WHERE status='imported'")
        return int(cur.fetchone()[0])
    finally:
        conn.close()


def test_backup_and_restore(tmp_path, monkeypatch):
    db = tmp_path / "main.db"
    bdir = tmp_path / "backups"
    monkeypatch.setattr("restaurant_analytics.database.db_manager.DEFAULT_DB", db)
    monkeypatch.setattr("restaurant_analytics.core.import_service.DEFAULT_DB", db)
    monkeypatch.setattr("restaurant_analytics.config.backup_dir", lambda: bdir)
    monkeypatch.setattr("restaurant_analytics.core.backup_service.backup_dir", lambda: bdir)

    init_db(db)
    demo = Path(__file__).resolve().parents[1] / "data" / "demo" / "demo_fruit_east_2026_11.xlsx"
    result = confirm_import(demo, store_code="fruit_east")
    assert result["batch_id"] > 0
    assert _count_imported(db) == 1

    backup = create_backup(note="unit-test")
    assert backup.exists()
    assert _count_imported(backup) == 1

    revoke_batch(result["batch_id"])
    assert _count_imported(db) == 0

    restore_backup(backup)
    assert _count_imported(db) == 1
    imported2 = fetch_all("SELECT COUNT(*) AS c FROM import_batches WHERE status='imported'")[0]["c"]
    assert imported2 == 1
