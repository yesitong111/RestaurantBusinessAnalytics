# -*- coding: utf-8 -*-
from __future__ import annotations

import plotly.express as px
import streamlit as st

from restaurant_analytics.core.analytics import (
    channel_breakdown,
    filter_by_date,
    kpi_snapshot,
    list_stores,
    load_expense_frame,
    load_income_frame,
    load_remit_frame,
)
from restaurant_analytics.database.db_manager import init_db
from restaurant_analytics.ui_utils import page_header, style_fig


def render() -> None:
    page_header("门店分析", "单店经营下钻 · 不同业态保留各自特征，不合并同名地址门店")
    init_db()
    stores = list_stores()
    if not stores:
        st.warning("暂无门店")
        return

    options = {
        f"{s['brand_name']}·{s['store_name']}（{s.get('business_type') or '-'}）": s
        for s in stores
    }
    c1, c2, c3 = st.columns([2, 1, 1])
    label = c1.selectbox("选择门店", list(options.keys()))
    start = c2.date_input("开始日期", value=None, key="store_start")
    end = c3.date_input("结束日期", value=None, key="store_end")
    store = options[label]
    store_ids = [store["store_id"]]
    start_s = start.isoformat() if start else None
    end_s = end.isoformat() if end else None

    expense = filter_by_date(load_expense_frame(store_ids), start_s, end_s)
    income = filter_by_date(load_income_frame(store_ids), start_s, end_s)
    remit = filter_by_date(load_remit_frame(store_ids), start_s, end_s)
    kpi = kpi_snapshot(expense, income, remit)

    st.markdown(
        f"**业态：** {store.get('business_type') or '-'} ｜ **门店代码：** `{store['store_code']}`"
    )
    if not income.empty:
        st.caption(
            "收入模板："
            + ", ".join(sorted(income["template_type"].dropna().unique()))
            + "（工作假设口径，详见指标说明）"
        )

    if kpi["store_count"] == 0 and expense.empty and income.empty:
        st.warning("该门店在当前筛选下暂无可计算数据。")
        return

    m1, m2, m3 = st.columns(3)
    m1.metric("登记收入", f"¥{kpi['registered_income_total']:,.2f}")
    m2.metric("公司回款", f"¥{kpi['remittance_total']:,.2f}")
    m3.metric("支出合计", f"¥{kpi['expense_total']:,.2f}")

    a, b = st.columns(2)
    with a:
        st.markdown("#### 日度登记收入趋势")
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
    with b:
        st.markdown("#### 支出分类（一级目录）")
        if expense.empty:
            st.info("暂无可计算数据")
        else:
            cat = expense.groupby("category_l1", as_index=False)["amount"].sum()
            fig = px.pie(cat, names="category_l1", values="amount", hole=0.4)
            st.plotly_chart(style_fig(fig), use_container_width=True)

    st.markdown("#### 收入来源构成")
    channels = channel_breakdown(income)
    if channels.empty or channels["金额"].sum() == 0:
        st.info("当前门店收入模板不含渠道拆分字段（或无果切渠道数据），因此不展示渠道构成。")
    else:
        fig = px.bar(
            channels,
            x="渠道",
            y="金额",
            labels={"金额": "金额（元）"},
            color_discrete_sequence=["#D97706"],
        )
        st.plotly_chart(style_fig(fig), use_container_width=True)

    if not income.empty and (income["template_type"] == "total_plus_sqb").any():
        st.markdown("#### 收钱吧金额（仅该模板）")
        sqb = float(income["amount_sqb"].fillna(0).sum())
        st.write(f"收钱吧合计：¥{sqb:,.2f}（已按 Excel 规则计入登记收入工作假设）")

    st.markdown("#### 门店经营明细")
    tabs = st.tabs(["收入明细", "支出明细", "回款明细"])
    with tabs[0]:
        st.dataframe(
            income[
                [
                    c
                    for c in [
                        "biz_date",
                        "weekday",
                        "template_type",
                        "amount_main",
                        "amount_sqb",
                        "channel_meituan",
                        "channel_taobao",
                        "channel_jd",
                        "channel_other",
                        "amount_registered",
                        "remark",
                    ]
                    if c in income.columns
                ]
            ]
            if not income.empty
            else income,
            use_container_width=True,
            hide_index=True,
        )
    with tabs[1]:
        st.dataframe(
            expense[
                ["biz_date", "category_l1", "category_l2", "amount", "remark", "date_filled"]
            ]
            if not expense.empty
            else expense,
            use_container_width=True,
            hide_index=True,
        )
    with tabs[2]:
        st.dataframe(
            remit[["biz_date", "remittance_type", "amount", "remark"]]
            if not remit.empty
            else remit,
            use_container_width=True,
            hide_index=True,
        )
