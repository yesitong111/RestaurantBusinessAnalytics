# -*- coding: utf-8 -*-
from __future__ import annotations

import plotly.express as px
import streamlit as st

from restaurant_analytics.core.analytics import (
    channel_breakdown,
    filter_by_date,
    last_import_time,
    list_stores,
    load_income_frame,
    load_remit_frame,
    monthly_income,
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


def render() -> None:
    page_header("收入分析", "登记收入与公司回款分列 · 不同收入模板保留口径差异")
    init_db()
    stores = list_stores()
    store_ids, start_s, end_s = render_filter_bar(stores, "inc")

    income = filter_by_date(load_income_frame(store_ids), start_s, end_s)
    remit = filter_by_date(load_remit_frame(store_ids), start_s, end_s)

    dates = []
    for frame in (income, remit):
        if not frame.empty and "biz_date" in frame.columns:
            dates.extend([d for d in frame["biz_date"].dropna().tolist() if d])
    meta_strip(
        min(dates) if dates else None,
        max(dates) if dates else None,
        last_import_time(),
    )

    if income.empty and remit.empty:
        empty_state("暂无可计算收入数据")
        return

    templates = sorted(income["template_type"].dropna().unique()) if not income.empty else []
    st.info(
        "工作假设：fruit=渠道合计；simple=金额列；sqb=金额+收钱吧。"
        f" 当前模板：{', '.join(templates) if templates else '-'}。"
        " 公司回款单独统计，不并入登记收入。"
    )

    reg = float(income["amount_registered"].fillna(0).sum()) if not income.empty else 0.0
    rem = float(remit["amount"].fillna(0).sum()) if not remit.empty else 0.0
    m1, m2, m3 = st.columns(3)
    kpi_card(m1, "登记收入", f"¥{reg:,.2f}", "registered_income")
    kpi_card(m2, "公司回款", f"¥{rem:,.2f}", "remittance")
    kpi_card(m3, "收入日记录数", str(0 if income.empty else len(income)), help_text="当前筛选下的日报行数。")

    a, b = st.columns(2)
    with a:
        st.markdown("#### 按日登记收入")
        if income.empty:
            empty_state("暂无日度收入")
        else:
            daily = (
                income.groupby("biz_date", as_index=False)["amount_registered"]
                .sum()
                .sort_values("biz_date")
            )
            fig = px.line(
                daily,
                x="biz_date",
                y="amount_registered",
                markers=True,
                labels={"biz_date": "日期", "amount_registered": "登记收入（元）"},
            )
            st.plotly_chart(style_fig(fig), use_container_width=True)
            with st.expander("查看日汇总明细"):
                searchable_table(daily, "inc_daily")
    with b:
        st.markdown("#### 按月汇总")
        monthly = monthly_income(income)
        if monthly.empty:
            empty_state("暂无月度收入")
        else:
            fig = px.bar(
                monthly,
                x="month",
                y="amount_registered",
                color="store_label",
                barmode="group",
                labels={
                    "month": "月份",
                    "amount_registered": "登记收入（元）",
                    "store_label": "门店",
                },
            )
            st.plotly_chart(style_fig(fig), use_container_width=True)

    c, d = st.columns(2)
    with c:
        st.markdown("#### 门店比较")
        if income.empty:
            empty_state("暂无门店收入")
        else:
            by_store = (
                income.groupby(["store_label", "business_type", "template_type"], as_index=False)[
                    "amount_registered"
                ]
                .sum()
                .sort_values("amount_registered", ascending=False)
            )
            fig = px.bar(
                by_store,
                x="store_label",
                y="amount_registered",
                color="business_type",
                hover_data=["template_type"],
                labels={
                    "store_label": "门店",
                    "amount_registered": "登记收入（元）",
                    "business_type": "业态",
                },
            )
            st.plotly_chart(style_fig(fig), use_container_width=True)
    with d:
        st.markdown("#### 收入来源构成（果切渠道模板）")
        channels = channel_breakdown(income)
        if channels.empty or channels["金额"].sum() == 0:
            st.caption("当前筛选无 fruit_channels 数据，不展示来源构成。")
        else:
            fig = px.pie(channels, names="渠道", values="金额", hole=0.4)
            st.plotly_chart(style_fig(fig), use_container_width=True)

    st.markdown("#### 收入明细")
    t1, t2 = st.tabs(["登记收入明细", "公司回款明细"])
    with t1:
        searchable_table(income, "inc_detail")
        export_csv_button(income, "income_detail", "inc_export")
    with t2:
        searchable_table(remit, "rem_detail")
        export_csv_button(remit, "remittance_detail", "rem_export")
