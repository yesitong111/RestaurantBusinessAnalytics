# -*- coding: utf-8 -*-
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

from restaurant_analytics.config import backup_dir
from restaurant_analytics.database import db_manager
from restaurant_analytics.database.db_manager import execute, init_db, resolve_db


def _current_db() -> Path:
    # Read DEFAULT_DB via module attribute so monkeypatch/tests stay consistent
    return resolve_db(db_manager.DEFAULT_DB)


def list_backups() -> list[Path]:
    d = backup_dir()
    d.mkdir(parents=True, exist_ok=True)
    manual = list(d.glob("analytics_backup_*.db"))
    safety = list(d.glob("analytics_prerestore_*.db"))
    return sorted(manual + safety, reverse=True)


def latest_backup() -> Optional[Path]:
    items = list_backups()
    return items[0] if items else None


def create_backup(note: str = "") -> Path:
    init_db()
    src = _current_db()
    if not src.exists():
        raise FileNotFoundError("当前模式数据库尚不存在，请先初始化或导入数据。")
    d = backup_dir()
    d.mkdir(parents=True, exist_ok=True)
    # Include microseconds so pre-restore safety copies never overwrite
    # a backup taken in the same second (Windows restore path).
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    dest = d / f"analytics_backup_{stamp}.db"
    shutil.copy2(src, dest)
    execute(
        "INSERT INTO operation_logs(action, detail) VALUES (?, ?)",
        ("backup", f"{dest.name}; {note}".strip("; ")),
    )
    return dest


def restore_backup(backup_file: Path) -> Path:
    """Restore selected backup. Keeps a pre-restore safety copy first."""
    init_db()
    backup_file = Path(backup_file).resolve()
    if not backup_file.exists():
        raise FileNotFoundError("备份文件不存在")
    if backup_file.suffix.lower() != ".db":
        raise ValueError("仅支持 .db 备份文件")

    current = _current_db()
    # Dedicated safety filename so we never overwrite the backup being restored
    d = backup_dir()
    d.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    safety = d / f"analytics_prerestore_{stamp}.db"
    shutil.copy2(current, safety)
    execute(
        "INSERT INTO operation_logs(action, detail) VALUES (?, ?)",
        ("backup", f"{safety.name}; pre-restore-safety before {backup_file.name}"),
    )
    # Overwrite in place (Windows-friendly vs rename-replace locks)
    shutil.copy2(backup_file, current)
    execute(
        "INSERT INTO operation_logs(action, detail) VALUES (?, ?)",
        (
            "restore",
            f"restored_from={backup_file.name}; safety_copy={safety.name}",
        ),
    )
    return current
