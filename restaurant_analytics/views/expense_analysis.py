# -*- coding: utf-8 -*-
from __future__ import annotations

import plotly.express as px
import streamlit as st

from restaurant_analytics.core.analytics import (
    filter_by_date,
    last_import_time,
    list_stores,
    load_expense_frame,
)
from restaurant_analytics.database.db_manager import init_db
from restaurant_analytics.ui_utils import (
    empty_state,
    export_csv_button,
    kpi_card,
    meta_strip,
    page_header,
    render_filter_bar,
    searchable_table,
    style_fig,
)

EXPECTED_L1 = ["自行采购", "公司采购", "人员支出", "运营支出"]


def render() -> None:
    page_header("支出分析", "一级/二级目录构成与门店对比 · 缺失分类不补造数据")
    init_db()
    stores = list_stores()
    store_ids, start_s, end_s = render_filter_bar(stores, "exp")
    expense = filter_by_date(load_expense_frame(store_ids), start_s, end_s)

    dates = (
        [d for d in expense["biz_date"].dropna().tolist() if d] if not expense.empty else []
    )
    meta_strip(
        min(dates) if dates else None,
        max(dates) if dates else None,
        last_import_time(),
    )

    if expense.empty:
        empty_state("暂无可计算支出数据")
        return

    total = float(expense["amount"].fillna(0).sum())
    c0, _, _ = st.columns(3)
    kpi_card(c0, "支出总额", f"¥{total:,.2f}", "expense_total")

    present = set(expense["category_l1"].dropna().unique())
    missing = [x for x in EXPECTED_L1 if x not in present]
    if missing:
        st.caption("当前筛选未出现的一级目录（不补零）：" + "、".join(missing))

    a, b = st.columns(2)
    with a:
        st.markdown("#### 一级目录构成")
        cat = (
            expense.groupby("category_l1", as_index=False)["amount"]
            .sum()
            .sort_values("amount", ascending=False)
        )
        fig = px.pie(cat, names="category_l1", values="amount", hole=0.42)
        st.plotly_chart(style_fig(fig), use_container_width=True)
        with st.expander("查看一级目录汇总明细"):
            searchable_table(cat, "exp_l1")
    with b:
        st.markdown("#### 二级目录排行（Top 15）")
        top = (
            expense.groupby("category_l2", as_index=False)["amount"]
            .sum()
            .sort_values("amount", ascending=False)
            .head(15)
        )
        fig = px.bar(
            top,
            x="amount",
            y="category_l2",
            orientation="h",
            labels={"amount": "支出（元）", "category_l2": "二级目录"},
        )
        st.plotly_chart(style_fig(fig), use_container_width=True)

    c, d = st.columns(2)
    with c:
        st.markdown("#### 门店支出对比")
        by_store = (
            expense.groupby(["store_label", "business_type"], as_index=False)["amount"]
            .sum()
            .sort_values("amount", ascending=False)
        )
        fig = px.bar(
            by_store,
            x="store_label",
            y="amount",
            color="business_type",
            labels={"store_label": "门店", "amount": "支出（元）", "business_type": "业态"},
        )
        st.plotly_chart(style_fig(fig), use_container_width=True)
    with d:
        st.markdown("#### 每日支出趋势")
        daily = (
            expense.dropna(subset=["biz_date"])
            .groupby("biz_date", as_index=False)["amount"]
            .sum()
            .sort_values("biz_date")
        )
        if daily.empty:
            empty_state("暂无日度支出")
        else:
            fig = px.line(
                daily,
                x="biz_date",
                y="amount",
                markers=True,
                labels={"biz_date": "日期", "amount": "支出（元）"},
            )
            st.plotly_chart(style_fig(fig), use_container_width=True)

    st.markdown("#### 月度支出趋势")
    tmp = expense.dropna(subset=["biz_date"]).copy()
    tmp["month"] = tmp["biz_date"].astype(str).str.slice(0, 7)
    monthly = tmp.groupby(["month", "store_label"], as_index=False)["amount"].sum()
    fig = px.bar(
        monthly,
        x="month",
        y="amount",
        color="store_label",
        barmode="group",
        labels={"month": "月份", "amount": "支出（元）", "store_label": "门店"},
    )
    st.plotly_chart(style_fig(fig), use_container_width=True)

    st.markdown("#### 支出明细")
    sort_col = st.selectbox("排序字段", ["amount", "biz_date", "category_l1", "category_l2"], index=0)
    ascending = st.checkbox("升序", value=False)
    view = expense.sort_values(sort_col, ascending=ascending)
    searchable_table(view, "exp_detail")
    export_csv_button(view, "expense_detail", "exp_export")
