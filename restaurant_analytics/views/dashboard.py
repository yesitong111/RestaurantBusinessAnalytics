# -*- coding: utf-8 -*-
from __future__ import annotations

import plotly.express as px
import streamlit as st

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
from restaurant_analytics.ui_utils import meta_chips, page_header, render_filter_bar, style_fig


def render() -> None:
    page_header("经营总览", "多门店经营关键指标与对比 · 指标均来自 SQLite 动态查询")
    init_db()

    top = st.columns([1, 1, 2])
    with top[0]:
        if st.button("装载演示数据", use_container_width=True):
            results = seed_demo_imports()
            if results:
                st.success(f"已导入 {len(results)} 个演示批次")
                st.rerun()
            else:
                st.info("库中已有导入批次，未重复装载。")

    stores = list_stores()
    if not stores:
        st.warning("暂无门店主数据。")
        return

    store_ids, start_s, end_s = render_filter_bar(stores, "dash")

    expense = filter_by_date(load_expense_frame(store_ids), start_s, end_s)
    income = filter_by_date(load_income_frame(store_ids), start_s, end_s)
    remit = filter_by_date(load_remit_frame(store_ids), start_s, end_s)
    kpi = kpi_snapshot(expense, income, remit)

    meta_chips(kpi["coverage_start"], kpi["coverage_end"], last_import_time())

    if kpi["store_count"] == 0 and expense.empty and income.empty:
        st.warning("当前筛选下暂无可计算数据。请先导入或装载演示数据。")
        return

    if len(kpi["income_templates"]) > 1:
        st.info(
            "当前筛选包含多种收入模板（"
            + " / ".join(kpi["income_templates"])
            + "）。登记收入已按各模板工作假设计算，跨模板比较请结合口径说明。"
        )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("登记收入", f"¥{kpi['registered_income_total']:,.2f}")
    m2.metric("公司回款", f"¥{kpi['remittance_total']:,.2f}")
    m3.metric("支出合计", f"¥{kpi['expense_total']:,.2f}")
    m4.metric("已导入门店数", kpi["store_count"])
    st.caption("未展示净利润/毛利/客单价：当前台账字段不支持。登记收入与公司回款分列，不自动合并。")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### 每日登记收入趋势")
        if income.empty:
            st.info("暂无可计算数据")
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
            st.info("暂无可计算数据")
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
                color_discrete_sequence=["#0F766E"],
            )
            st.plotly_chart(style_fig(fig), use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        st.markdown("#### 支出分类构成（一级目录）")
        if expense.empty:
            st.info("暂无可计算数据")
        else:
            cat = expense.groupby("category_l1", as_index=False)["amount"].sum()
            fig = px.pie(
                cat,
                names="category_l1",
                values="amount",
                hole=0.45,
            )
            st.plotly_chart(style_fig(fig), use_container_width=True)

    with c4:
        st.markdown("#### 各门店支出对比")
        if expense.empty:
            st.info("暂无可计算数据")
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
                color_discrete_sequence=["#2563EB"],
            )
            st.plotly_chart(style_fig(fig), use_container_width=True)

    st.markdown("#### 门店经营汇总表")
    summary = store_summary_table(expense, income, remit)
    st.dataframe(summary, use_container_width=True, hide_index=True)

    left, right = st.columns(2)
    with left:
        st.markdown("#### 最新导入批次")
        batches = load_batches_frame()
        if batches.empty:
            st.info("暂无导入记录")
        else:
            st.dataframe(
                batches[
                    [
                        "batch_id",
                        "store_label",
                        "source_filename",
                        "period_label",
                        "row_count",
                        "imported_at",
                    ]
                ].head(8),
                use_container_width=True,
                hide_index=True,
            )
    with right:
        st.markdown("#### 数据异常提示")
        issues = quality_issue_summary(15)
        if issues.empty:
            st.success("当前导入批次无 error/warning 级异常。")
        else:
            st.dataframe(issues, use_container_width=True, hide_index=True)
