# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from restaurant_analytics.core.analytics import (
    filter_by_date,
    kpi_snapshot,
    load_expense_frame,
    load_income_frame,
    load_remit_frame,
)
from restaurant_analytics.core.import_service import seed_demo_imports
from restaurant_analytics.database.db_manager import fetch_all, init_db
from restaurant_analytics.ui_utils import page_header

st.set_page_config(page_title="经营总览", layout="wide")
page_header("经营总览", "基于已导入批次的真实统计 · 无数据时请先导入或一键装载演示数据")

init_db()

if st.button("一键装载演示数据（仅当库中无已导入批次时生效）"):
    results = seed_demo_imports()
    if results:
        st.success(f"已导入 {len(results)} 个演示批次")
    else:
        st.info("库中已有导入批次，未重复装载。如需重建请到“导入历史”撤销后重试。")

stores = fetch_all("SELECT store_id, brand_name, store_name, business_type, store_code FROM stores ORDER BY store_id")
store_options = {
    f"{r['brand_name']}·{r['store_name']}（{r['business_type'] or '-'}）": r["store_id"] for r in stores
}

c1, c2, c3 = st.columns([2, 1, 1])
selected_labels = c1.multiselect("门店筛选", list(store_options.keys()), default=list(store_options.keys()))
start = c2.date_input("开始日期", value=None)
end = c3.date_input("结束日期", value=None)

store_ids = [store_options[x] for x in selected_labels] if selected_labels else []
start_s = start.isoformat() if start else None
end_s = end.isoformat() if end else None

expense = filter_by_date(load_expense_frame(store_ids), start_s, end_s)
income = filter_by_date(load_income_frame(store_ids), start_s, end_s)
remit = filter_by_date(load_remit_frame(store_ids), start_s, end_s)
kpi = kpi_snapshot(expense, income, remit)

if kpi["store_count"] == 0 and expense.empty and income.empty:
    st.warning("当前没有可展示的已导入数据。请前往「数据导入」，或点击上方装载演示数据。")
    st.stop()

m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("门店数", kpi["store_count"])
m2.metric("登记收入", f"¥{kpi['registered_income_total']:,.2f}")
m3.metric("支出合计", f"¥{kpi['expense_total']:,.2f}")
m4.metric("公司回款", f"¥{kpi['remittance_total']:,.2f}")
m5.metric("结余(工作假设)", f"¥{kpi['balance_working_assumption']:,.2f}")

st.caption(
    f"数据覆盖：{kpi['coverage_start'] or '-'} ~ {kpi['coverage_end'] or '-'} ｜ "
    "订单量/客单价：当前数据不支持此项分析 ｜ 毛利/净利：当前数据不支持此项分析"
)

st.subheader("门店登记收入对比")
if income.empty:
    st.info("无收入明细")
else:
    by_store = (
        income.groupby("store_label", as_index=False)["amount_registered"].sum()
        .sort_values("amount_registered", ascending=False)
    )
    fig = px.bar(by_store, x="store_label", y="amount_registered", labels={"store_label": "门店", "amount_registered": "登记收入"})
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=30, b=10))
    st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("登记收入趋势")
    if income.empty:
        st.info("无数据")
    else:
        trend = income.groupby("biz_date", as_index=False)["amount_registered"].sum().sort_values("biz_date")
        fig = px.line(trend, x="biz_date", y="amount_registered", markers=True,
                      labels={"biz_date": "日期", "amount_registered": "登记收入"})
        fig.update_layout(height=340, margin=dict(l=10, r=10, t=30, b=10))
        st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("支出结构（一级目录）")
    if expense.empty:
        st.info("无数据")
    else:
        cat = expense.groupby("category_l1", as_index=False)["amount"].sum()
        fig = px.pie(cat, names="category_l1", values="amount", hole=0.35)
        fig.update_layout(height=340, margin=dict(l=10, r=10, t=30, b=10))
        st.plotly_chart(fig, use_container_width=True)

st.subheader("门店销售排名（按登记收入）")
if income.empty:
    st.info("无数据")
else:
    rank = (
        income.groupby(["store_label", "business_type"], as_index=False)["amount_registered"].sum()
        .sort_values("amount_registered", ascending=False)
    )
    rank.insert(0, "排名", range(1, len(rank) + 1))
    st.dataframe(rank, use_container_width=True, hide_index=True)

batches = fetch_all(
    """
    SELECT MAX(imported_at) AS last_import
    FROM import_batches WHERE status = 'imported'
    """
)
st.caption(f"最近导入时间：{(batches[0]['last_import'] if batches else None) or '-'}")
