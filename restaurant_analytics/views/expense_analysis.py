# -*- coding: utf-8 -*-
from __future__ import annotations

from pathlib import Path

import plotly.express as px
import streamlit as st

from restaurant_analytics.core.analytics import (
    filter_by_date,
    list_stores,
    load_expense_frame,
)
from restaurant_analytics.database.db_manager import init_db
from restaurant_analytics.ui_utils import page_header, render_filter_bar, style_fig

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_L1 = ["自行采购", "公司采购", "人员支出", "运营支出"]


def render() -> None:
    page_header("支出分析", "基于一级/二级目录的支出构成与门店对比 · 不虚构缺失类别金额")
    init_db()
    stores = list_stores()
    store_ids, start_s, end_s = render_filter_bar(stores, "exp")
    expense = filter_by_date(load_expense_frame(store_ids), start_s, end_s)

    if expense.empty:
        st.warning("暂无可计算数据")
        return

    total = float(expense["amount"].fillna(0).sum())
    st.metric("支出总额", f"¥{total:,.2f}")

    present = set(expense["category_l1"].dropna().unique())
    missing = [x for x in EXPECTED_L1 if x not in present]
    if missing:
        st.caption("当前筛选未出现的一级目录（不补零）：" + "、".join(missing))

    a, b = st.columns(2)
    with a:
        st.markdown("#### 一级目录支出构成")
        cat = (
            expense.groupby("category_l1", as_index=False)["amount"]
            .sum()
            .sort_values("amount", ascending=False)
        )
        fig = px.pie(cat, names="category_l1", values="amount", hole=0.42)
        st.plotly_chart(style_fig(fig), use_container_width=True)
    with b:
        st.markdown("#### 二级目录支出排行（Top 15）")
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
            color_discrete_sequence=["#0F766E"],
        )
        st.plotly_chart(style_fig(fig), use_container_width=True)

    c, d = st.columns(2)
    with c:
        st.markdown("#### 不同门店支出比较")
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
            st.info("暂无可计算数据")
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
    if tmp.empty:
        st.info("暂无可计算数据")
    else:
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

    st.markdown("#### 支出明细表")
    st.dataframe(
        expense[
            [
                "biz_date",
                "store_label",
                "business_type",
                "category_l1",
                "category_l2",
                "amount",
                "remark",
                "date_filled",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )

    if st.button("导出当前支出筛选结果 CSV"):
        import pandas as pd

        export_dir = ROOT / "data" / "exports"
        export_dir.mkdir(parents=True, exist_ok=True)
        stamp = pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
        path = export_dir / f"expense_detail_{stamp}.csv"
        expense.to_csv(path, index=False, encoding="utf-8-sig")
        st.success(f"已导出：{path.name}")
