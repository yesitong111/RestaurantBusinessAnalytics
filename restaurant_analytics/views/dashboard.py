# -*- coding: utf-8 -*-
from __future__ import annotations

import plotly.express as px
import streamlit as st

from restaurant_analytics.config import is_demo_mode
from restaurant_analytics.core.analytics import (
    filter_by_date,
    kpi_snapshot,
    last_import_time,
    list_stores,
    load_batches_frame,
    load_expense_frame,
    load_income_frame,
    load_remit_frame,
    quality_issue_summary,
    store_summary_table,
)
from restaurant_analytics.core.import_service import seed_demo_imports
from restaurant_analytics.database.db_manager import init_db
from restaurant_analytics.ui_utils import (
    empty_state,
    export_csv_button,
    kpi_card,
    meta_strip,
    page_header,
    rename_columns,
    render_filter_bar,
    searchable_table,
    style_fig,
)


def render() -> None:
    page_header("经营总览", "多门店关键指标一页掌握 · KPI 与图表共用同一组筛选条件")
    init_db()

    if is_demo_mode():
        cols = st.columns([1, 3])
        with cols[0]:
            if st.button("装载演示数据", use_container_width=True):
                results = seed_demo_imports()
                if results:
                    st.success(f"已导入 {len(results)} 个演示批次")
                    st.rerun()
                else:
                    st.info("演示库已有导入批次，未重复装载。")

    stores = list_stores()
    if not stores:
        empty_state("暂无门店主数据", "请检查数据库初始化。")
        return

    store_ids, start_s, end_s = render_filter_bar(stores, "dash")

    # Single filtered dataset for KPI + charts + tables
    expense = filter_by_date(load_expense_frame(store_ids), start_s, end_s)
    income = filter_by_date(load_income_frame(store_ids), start_s, end_s)
    remit = filter_by_date(load_remit_frame(store_ids), start_s, end_s)
    kpi = kpi_snapshot(expense, income, remit)

    meta_strip(kpi["coverage_start"], kpi["coverage_end"], last_import_time())

    if kpi["store_count"] == 0 and expense.empty and income.empty and remit.empty:
        empty_state(
            "当前筛选条件下暂无可计算数据",
            "请调整日期/门店，或先在演示模式装载演示数据 / 在本地模式导入 Excel。",
        )
        return

    if len(kpi.get("income_templates", [])) > 1:
        st.info(
            "当前筛选包含多种收入模板（"
            + " / ".join(kpi["income_templates"])
            + "）。登记收入按各模板工作假设计算，跨模板比较请结合口径说明。"
        )

    m1, m2, m3, m4 = st.columns(4)
    kpi_card(m1, "登记收入", f"¥{kpi['registered_income_total']:,.2f}", "registered_income")
    kpi_card(m2, "公司回款", f"¥{kpi['remittance_total']:,.2f}", "remittance")
    kpi_card(m3, "支出合计", f"¥{kpi['expense_total']:,.2f}", "expense_total")
    kpi_card(m4, "数据覆盖门店数", str(kpi["store_count"]), "store_count")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### 每日登记收入趋势")
        if income.empty:
            empty_state("暂无收入趋势数据")
        else:
            trend = (
                income.groupby("biz_date", as_index=False)["amount_registered"]
                .sum()
                .sort_values("biz_date")
            )
            fig = px.line(
                trend,
                x="biz_date",
                y="amount_registered",
                markers=True,
                labels={"biz_date": "日期", "amount_registered": "登记收入（元）"},
            )
            st.plotly_chart(style_fig(fig), use_container_width=True)
    with c2:
        st.markdown("#### 各门店登记收入对比")
        if income.empty:
            empty_state("暂无门店收入对比数据")
        else:
            by_store = (
                income.groupby("store_label", as_index=False)["amount_registered"]
                .sum()
                .sort_values("amount_registered", ascending=False)
            )
            fig = px.bar(
                by_store,
                x="store_label",
                y="amount_registered",
                labels={"store_label": "门店", "amount_registered": "登记收入（元）"},
            )
            st.plotly_chart(style_fig(fig), use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        st.markdown("#### 支出分类构成（一级目录）")
        if expense.empty:
            empty_state("暂无支出分类数据")
        else:
            cat = expense.groupby("category_l1", as_index=False)["amount"].sum()
            fig = px.pie(cat, names="category_l1", values="amount", hole=0.45)
            st.plotly_chart(style_fig(fig), use_container_width=True)
    with c4:
        st.markdown("#### 各门店支出对比")
        if expense.empty:
            empty_state("暂无门店支出对比数据")
        else:
            by_store = (
                expense.groupby("store_label", as_index=False)["amount"]
                .sum()
                .sort_values("amount", ascending=False)
            )
            fig = px.bar(
                by_store,
                x="store_label",
                y="amount",
                labels={"store_label": "门店", "amount": "支出（元）"},
            )
            st.plotly_chart(style_fig(fig), use_container_width=True)

    st.markdown("#### 门店经营汇总表")
    summary = store_summary_table(expense, income, remit)
    st.dataframe(rename_columns(summary) if not summary.empty else summary, use_container_width=True, hide_index=True)
    export_csv_button(summary, "dashboard_store_summary", "dash_export_summary")

    with st.expander("查看当前筛选下的收入/支出明细（可追溯）", expanded=False):
        tabs = st.tabs(["收入明细", "支出明细", "回款明细"])
        with tabs[0]:
            searchable_table(income, "dash_inc")
        with tabs[1]:
            searchable_table(expense, "dash_exp")
        with tabs[2]:
            searchable_table(remit, "dash_rem")

    left, right = st.columns(2)
    with left:
        st.markdown("#### 最新导入批次")
        batches = load_batches_frame()
        if batches.empty:
            empty_state("暂无导入记录")
        else:
            show = batches[
                [
                    "batch_id",
                    "store_label",
                    "source_filename",
                    "period_label",
                    "row_count",
                    "imported_at",
                ]
            ].head(8)
            st.dataframe(rename_columns(show), use_container_width=True, hide_index=True)
    with right:
        st.markdown("#### 数据质量提醒")
        issues = quality_issue_summary(15)
        if issues.empty:
            st.success("当前导入批次无 error/warning 级异常。")
        else:
            st.dataframe(rename_columns(issues), use_container_width=True, hide_index=True)
            st.caption("可前往「数据质量」查看完整异常明细。")
