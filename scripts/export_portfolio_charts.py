# -*- coding: utf-8 -*-
"""Export key Plotly charts for portfolio (does not require browser UI)."""

from pathlib import Path

import plotly.express as px

from restaurant_analytics.core.analytics import (
    load_expense_frame,
    load_income_frame,
    store_summary_table,
    load_remit_frame,
)
from restaurant_analytics.database.db_manager import init_db
from restaurant_analytics.ui_utils import style_fig

OUT = Path(__file__).resolve().parents[1] / "docs" / "portfolio" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)


def main() -> None:
    init_db()
    income = load_income_frame()
    expense = load_expense_frame()
    remit = load_remit_frame()
    if income.empty:
        print("no data")
        return

    trend = income.groupby("biz_date", as_index=False)["amount_registered"].sum().sort_values("biz_date")
    fig = style_fig(px.line(trend, x="biz_date", y="amount_registered", markers=True, title="每日登记收入趋势（演示数据）"))
    fig.write_html(OUT / "chart_income_trend.html")

    by_store = income.groupby("store_label", as_index=False)["amount_registered"].sum()
    fig2 = style_fig(px.bar(by_store, x="store_label", y="amount_registered", title="各门店登记收入对比（演示数据）"))
    fig2.write_html(OUT / "chart_store_income.html")

    cat = expense.groupby("category_l1", as_index=False)["amount"].sum()
    fig3 = style_fig(px.pie(cat, names="category_l1", values="amount", hole=0.45, title="支出一级目录构成（演示数据）"))
    fig3.write_html(OUT / "chart_expense_mix.html")

    summary = store_summary_table(expense, income, remit)
    summary.to_csv(OUT / "store_summary_table.csv", index=False, encoding="utf-8-sig")
    print("wrote charts to", OUT)


if __name__ == "__main__":
    main()
