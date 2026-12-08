# -*- coding: utf-8 -*-
from __future__ import annotations

from pathlib import Path

import plotly.express as px
import streamlit as st

from restaurant_analytics.core.analytics import (
    channel_breakdown,
    filter_by_date,
    list_stores,
    load_income_frame,
    load_remit_frame,
    monthly_income,
)
from restaurant_analytics.database.db_manager import init_db
from restaurant_analytics.ui_utils import page_header, render_filter_bar, style_fig

ROOT = Path(__file__).resolve().parents[2]


def render() -> None:
    page_header("收入分析", "登记收入与公司回款分列展示 · 不强制合并不同收入版式字段")
    init_db()
    stores = list_stores()
    store_ids, start_s, end_s = render_filter_bar(stores, "inc")

    income = filter_by_date(load_income_frame(store_ids), start_s, end_s)
    remit = filter_by_date(load_remit_frame(store_ids), start_s, end_s)

    if income.empty and remit.empty:
        st.warning("暂无可计算数据")
        return

    templates = sorted(income["template_type"].dropna().unique()) if not income.empty else []
    st.info(
        "工作假设：登记收入按模板计算（fruit=渠道合计；simple=金额；sqb=金额+收钱吧）。"
        f" 当前模板：{', '.join(templates) if templates else '-'}。"
        " 公司回款单独统计，不并入登记收入。"
    )

    reg = float(income["amount_registered"].fillna(0).sum()) if not income.empty else 0.0
    rem = float(remit["amount"].fillna(0).sum()) if not remit.empty else 0.0
    m1, m2, m3 = st.columns(3)
    m1.metric("登记收入", f"¥{reg:,.2f}")
    m2.metric("公司回款", f"¥{rem:,.2f}")
    m3.metric("收入日记录数", 0 if income.empty else len(income))

    a, b = st.columns(2)
    with a:
        st.markdown("#### 每日登记收入变化")
        if income.empty:
            st.info("暂无可计算数据")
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
    with b:
        st.markdown("#### 月度收入汇总")
        monthly = monthly_income(income)
        if monthly.empty:
            st.info("暂无可计算数据")
        else:
            fig = px.bar(
                monthly,
                x="month",
                y="amount_registered",
                color="store_label",
                barmode="group",
                labels={"month": "月份", "amount_registered": "登记收入（元）", "store_label": "门店"},
            )
            st.plotly_chart(style_fig(fig), use_container_width=True)

    c, d = st.columns(2)
    with c:
        st.markdown("#### 各门店登记收入比较")
        if income.empty:
            st.info("暂无可计算数据")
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
                labels={"store_label": "门店", "amount_registered": "登记收入（元）", "business_type": "业态"},
            )
            st.plotly_chart(style_fig(fig), use_container_width=True)
            st.caption("悬停可查看收入模板；仅同口径指标才适合直接对比。")
    with d:
        st.markdown("#### 已存在收入来源构成（果切渠道模板）")
        channels = channel_breakdown(income)
        if channels.empty or channels["金额"].sum() == 0:
            st.info("当前筛选下没有 fruit_channels 渠道字段数据，故不展示来源构成。")
        else:
            fig = px.pie(channels, names="渠道", values="金额", hole=0.4)
            st.plotly_chart(style_fig(fig), use_container_width=True)

    st.markdown("#### 收入明细表")
    detail_tab, remit_tab = st.tabs(["登记收入明细", "公司回款明细"])
    with detail_tab:
        st.dataframe(income, use_container_width=True, hide_index=True)
    with remit_tab:
        st.dataframe(remit, use_container_width=True, hide_index=True)

    if st.button("导出当前收入筛选结果 CSV"):
        export_dir = ROOT / "data" / "exports"
        export_dir.mkdir(parents=True, exist_ok=True)
        stamp = pd_timestamp()
        p1 = export_dir / f"income_detail_{stamp}.csv"
        p2 = export_dir / f"remittance_detail_{stamp}.csv"
        income.to_csv(p1, index=False, encoding="utf-8-sig")
        remit.to_csv(p2, index=False, encoding="utf-8-sig")
        st.success(f"已导出：{p1.name} , {p2.name}")


def pd_timestamp() -> str:
    import pandas as pd

    return pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
