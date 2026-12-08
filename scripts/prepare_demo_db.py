# -*- coding: utf-8 -*-
"""Rebuild demo SQLite and seed showcase ledgers before Streamlit starts."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["RBA_DATA_MODE"] = "demo"

from restaurant_analytics.config import db_path, mode_root  # noqa: E402
from restaurant_analytics.core.import_service import seed_demo_imports  # noqa: E402
from restaurant_analytics.database.db_manager import fetch_all, init_db  # noqa: E402


def main() -> None:
    # Fresh demo DB each prepare so regenerated ledgers always show up
    root = mode_root()
    root.mkdir(parents=True, exist_ok=True)
    current = db_path()
    if current.exists():
        backup = root / "analytics.prev.db"
        shutil.copy2(current, backup)
        current.unlink()

    init_db()
    results = seed_demo_imports(force=True)
    imported = fetch_all("SELECT COUNT(*) AS c FROM import_batches WHERE status='imported'")[0]["c"]
    income = fetch_all("SELECT COUNT(*) AS c FROM income_daily")[0]["c"]
    expense = fetch_all("SELECT COUNT(*) AS c FROM expense_lines")[0]["c"]
    stores = fetch_all(
        """
        SELECT s.store_code, COUNT(DISTINCT i.biz_date) AS income_days
        FROM stores s
        LEFT JOIN income_daily i ON i.store_id = s.store_id
        GROUP BY s.store_code
        ORDER BY s.store_code
        """
    )
    print(f"demo db: {current}")
    print(f"seeded_batches: {len(results)} / imported={imported}")
    print(f"income_daily_rows: {income}")
    print(f"expense_lines: {expense}")
    for row in stores:
        print(f"  store {row['store_code']}: income_days={row['income_days']}")
    if imported < 4 or income == 0:
        raise SystemExit("演示数据装载不完整，请检查 data/test_ledgers")


if __name__ == "__main__":
    main()
