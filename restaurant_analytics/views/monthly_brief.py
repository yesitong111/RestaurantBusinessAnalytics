# -*- coding: utf-8 -*-
from __future__ import annotations

import pandas as pd
import streamlit as st

from restaurant_analytics.core.analytics import (
    filter_by_date,
    kpi_snapshot,
    last_import_time,
    list_stores,
    load_expense_frame,
    load_income_frame,
    load_remit_frame,
    quality_issue_summary,
    store_summary_table,
)
from restaurant_analytics.database.db_manager import init_db
from restaurant_analytics.ui_utils import (
    chart_donut,
    chart_income_trend,
    empty_state,
    kpi_card,
    meta_strip,
    page_header,
    rename_columns,
    section_title,
)


def render() -> None:
    page_header(
        "月度经营简报",
        "基于已导入台账自动汇总。无上月数据时不做同比/环比；不分析未确认的盈利能力。",
    )
    init_db()
    stores = list_stores()
    if not stores:
        empty_state("暂无门店")
        return

    income_all = load_income_frame()
    months = sorted(
        {
            str(d)[:7]
            for d in (income_all["biz_date"].dropna().tolist() if not income_all.empty else [])
            if d
        },
        reverse=True,
    )
    if not months:
        empty_state("暂无收入日数据，无法生成简报", "请先装载演示数据或导入台账。")
        return

    month = st.selectbox("选择月份", months, index=0)
    start_s, end_s = f"{month}-01", f"{month}-31"
    store_ids = [s["store_id"] for s in stores]

    expense = filter_by_date(load_expense_frame(store_ids), start_s, end_s)
    income = filter_by_date(load_income_frame(store_ids), start_s, end_s)
    remit = filter_by_date(load_remit_frame(store_ids), start_s, end_s)
    kpi = kpi_snapshot(expense, income, remit)
    meta_strip(kpi["coverage_start"], kpi["coverage_end"], last_import_time())

    m1, m2, m3, m4 = st.columns(4)
    kpi_card(m1, "本月登记收入", f"¥{kpi['registered_income_total']:,.2f}", "registered_income")
    kpi_card(m2, "本月公司回款", f"¥{kpi['remittance_total']:,.2f}", "remittance")
    kpi_card(m3, "本月支出合计", f"¥{kpi['expense_total']:,.2f}", "expense_total")
    kpi_card(m4, "覆盖门店数", str(kpi["store_count"]), "store_count")

    st.caption("不做净利润/毛利/客单价。无上月可比数据时不展示同比环比。")

    section_title("每日登记收入趋势")
    if income.empty:
        empty_state("本月无收入趋势")
    else:
        trend = (
            income.groupby("biz_date", as_index=False)["amount_registered"].sum().sort_values("biz_date")
        )
        st.plotly_chart(chart_income_trend(trend), use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        section_title("支出构成")
        if expense.empty:
            empty_state("本月无支出")
        else:
            cat = expense.groupby("category_l1", as_index=False)["amount"].sum()
            st.plotly_chart(chart_donut(cat, "category_l1", "amount"), use_container_width=True)
    with c2:
        section_title("门店差异")
        summary = store_summary_table(expense, income, remit)
        st.dataframe(
            rename_columns(summary) if not summary.empty else summary,
            use_container_width=True,
            hide_index=True,
        )

    section_title("数据缺失与异常提示")
    issues = quality_issue_summary(20)
    if issues.empty:
        st.success("当前活跃批次无明显 error/warning。")
    else:
        st.dataframe(rename_columns(issues), use_container_width=True, hide_index=True)
        st.caption("完整明细请到「数据质量」。assumption（如日期填充）不视为阻断错误。")
