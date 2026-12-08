from restaurant_analytics.core.analytics import (
    kpi_snapshot,
    load_expense_frame,
    load_income_frame,
    load_remit_frame,
)
from restaurant_analytics.core.import_service import seed_demo_imports
from restaurant_analytics.database.db_manager import fetch_all, init_db

init_db()
print("seeded", len(seed_demo_imports()))
exp = load_expense_frame()
inc = load_income_frame()
rem = load_remit_frame()
print(kpi_snapshot(exp, inc, rem))
print("imported_batches", fetch_all("SELECT COUNT(*) AS c FROM import_batches WHERE status='imported'")[0]["c"])
