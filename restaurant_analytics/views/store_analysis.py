# -*- coding: utf-8 -*-
from __future__ import annotations

import plotly.express as px
import streamlit as st

from restaurant_analytics.core.analytics import (
    channel_breakdown,
    filter_by_date,
    kpi_snapshot,
    last_import_time,
    list_stores,
    load_expense_frame,
    load_income_frame,
    load_remit_frame,
)
from restaurant_analytics.database.db_manager import init_db
from restaurant_analytics.ui_utils import (
    empty_state,
    export_csv_button,
    kpi_card,
    meta_strip,
    page_header,
    searchable_table,
    style_fig,
)


def render() -> None:
    page_header("门店分析", "单店下钻 · 东沙米线与东沙果切保持独立，不按同名地址合并")
    init_db()
    stores = list_stores()
    if not stores:
        empty_state("暂无门店")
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
    meta_strip(kpi["coverage_start"], kpi["coverage_end"], last_import_time())

    st.markdown(
        f"**业态：** {store.get('business_type') or '-'} ｜ **门店代码：** `{store['store_code']}`"
    )
    if not income.empty:
        templates = sorted(income["template_type"].dropna().unique())
        st.info(
            "本店收入模板："
            + ", ".join(templates)
            + "。不同模板登记收入口径可能不同，跨业态比较请谨慎。"
        )

    if kpi["store_count"] == 0 and expense.empty and income.empty:
        empty_state("该门店在当前筛选下暂无可计算数据")
        return

    m1, m2, m3 = st.columns(3)
    kpi_card(m1, "登记收入", f"¥{kpi['registered_income_total']:,.2f}", "registered_income")
    kpi_card(m2, "公司回款", f"¥{kpi['remittance_total']:,.2f}", "remittance")
    kpi_card(m3, "支出合计", f"¥{kpi['expense_total']:,.2f}", "expense_total")

    a, b = st.columns(2)
    with a:
        st.markdown("#### 收入趋势")
        if income.empty:
            empty_state("暂无收入数据")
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
        st.markdown("#### 一级支出分类")
        if expense.empty:
            empty_state("暂无支出数据")
        else:
            cat = expense.groupby("category_l1", as_index=False)["amount"].sum()
            fig = px.pie(cat, names="category_l1", values="amount", hole=0.4)
            st.plotly_chart(style_fig(fig), use_container_width=True)

    st.markdown("#### 二级目录支出排行")
    if expense.empty:
        empty_state("暂无二级目录数据")
    else:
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

    st.markdown("#### 收入来源构成")
    channels = channel_breakdown(income)
    if channels.empty or channels["金额"].sum() == 0:
        st.caption("当前门店模板不含果切渠道拆分字段，故不展示渠道构成（不补零伪装）。")
    else:
        fig = px.bar(channels, x="渠道", y="金额")
        st.plotly_chart(style_fig(fig), use_container_width=True)

    if not income.empty and (income["template_type"] == "total_plus_sqb").any():
        sqb = float(income["amount_sqb"].fillna(0).sum())
        st.caption(f"收钱吧合计：¥{sqb:,.2f}（已按 Excel 规则计入登记收入工作假设）")

    st.markdown("#### 门店经营明细")
    tabs = st.tabs(["收入明细", "支出明细", "回款明细"])
    with tabs[0]:
        searchable_table(income, "store_inc")
        export_csv_button(income, f"store_{store['store_code']}_income", "store_exp_inc")
    with tabs[1]:
        searchable_table(expense, "store_exp")
        export_csv_button(expense, f"store_{store['store_code']}_expense", "store_exp_exp")
    with tabs[2]:
        searchable_table(remit, "store_rem")
        export_csv_button(remit, f"store_{store['store_code']}_remit", "store_exp_rem")
