# -*- coding: utf-8 -*-
from __future__ import annotations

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
    chart_donut,
    chart_grouped_daily,
    chart_hbar,
    chart_income_trend,
    empty_state,
    export_csv_button,
    import_guide_panel,
    kpi_card,
    meta_strip,
    page_header,
    rename_columns,
    render_filter_bar,
    searchable_table,
    section_title,
)


def render() -> None:
    page_header("经营总览", "多门店关键指标一页掌握 · KPI 与图表共用同一组筛选条件")
    init_db()

    if is_demo_mode():
        notice = st.session_state.pop("rba_demo_seeded_notice", None)
        if notice:
            st.success(f"已自动装载 {notice} 份脱敏测试台账，各分析模块可直接查看。")
        cols = st.columns([1.4, 3])
        with cols[0]:
            if st.button("重新核对演示数据", use_container_width=True):
                results = seed_demo_imports()
                if results:
                    st.success(f"新导入 {len(results)} 个演示批次")
                    st.rerun()
                else:
                    st.info("演示库已有导入批次，无需重复装载。数据来自 data/test_ledgers。")

    stores = list_stores()
    if not stores:
        empty_state("暂无门店主数据", "请检查数据库初始化。")
        return

    store_ids, start_s, end_s = render_filter_bar(stores, "dash")

    expense = filter_by_date(load_expense_frame(store_ids), start_s, end_s)
    income = filter_by_date(load_income_frame(store_ids), start_s, end_s)
    remit = filter_by_date(load_remit_frame(store_ids), start_s, end_s)
    kpi = kpi_snapshot(expense, income, remit)

    meta_strip(kpi["coverage_start"], kpi["coverage_end"], last_import_time())

    if kpi["store_count"] == 0 and expense.empty and income.empty and remit.empty:
        empty_state(
            "当前筛选条件下暂无可计算数据",
            "本地模式请先导入练习样本或真实 Excel；演示模式可一键装载演示数据。",
        )
        import_guide_panel()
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

    section_title("趋势与对比")
    c1, c2 = st.columns(2)
    with c1:
        st.caption("每日登记收入趋势")
        if income.empty:
            empty_state("暂无收入趋势数据")
        else:
            trend = (
                income.groupby("biz_date", as_index=False)["amount_registered"]
                .sum()
                .sort_values("biz_date")
            )
            st.plotly_chart(chart_income_trend(trend), use_container_width=True)
    with c2:
        st.caption("各门店登记收入对比")
        if income.empty:
            empty_state("暂无门店收入对比数据")
        else:
            by_store = (
                income.groupby("store_label", as_index=False)["amount_registered"]
                .sum()
            )
            st.plotly_chart(
                chart_hbar(by_store, "store_label", "amount_registered", "登记收入（元）"),
                use_container_width=True,
            )

    c3, c4 = st.columns(2)
    with c3:
        st.caption("支出分类构成（一级目录）")
        if expense.empty:
            empty_state("暂无支出分类数据")
        else:
            cat = expense.groupby("category_l1", as_index=False)["amount"].sum()
            st.plotly_chart(chart_donut(cat, "category_l1", "amount"), use_container_width=True)
    with c4:
        st.caption("各门店支出对比")
        if expense.empty:
            empty_state("暂无门店支出对比数据")
        else:
            by_store = expense.groupby("store_label", as_index=False)["amount"].sum()
            st.plotly_chart(
                chart_hbar(by_store, "store_label", "amount", "支出（元）"),
                use_container_width=True,
            )

    section_title("收入与支出按日对照")
    if income.empty and expense.empty:
        empty_state("暂无按日对照数据")
    else:
        inc_d = (
            income.groupby("biz_date", as_index=False)["amount_registered"].sum()
            if not income.empty
            else None
        )
        exp_d = (
            expense.groupby("biz_date", as_index=False)["amount"].sum()
            if not expense.empty
            else None
        )
        st.plotly_chart(chart_grouped_daily(inc_d, exp_d), use_container_width=True)
        st.caption("登记收入与支出分列展示，不合并、不计算净利润。")

    section_title("门店经营汇总表")
    summary = store_summary_table(expense, income, remit)
    st.dataframe(
        rename_columns(summary) if not summary.empty else summary,
        use_container_width=True,
        hide_index=True,
    )
    export_csv_button(summary, "dashboard_store_summary", "dash_export_summary")

    with st.expander("查看当前筛选下的收入 / 支出 / 回款明细（可追溯）", expanded=False):
        tabs = st.tabs(["收入明细", "支出明细", "回款明细"])
        with tabs[0]:
            searchable_table(income, "dash_inc")
        with tabs[1]:
            searchable_table(expense, "dash_exp")
        with tabs[2]:
            searchable_table(remit, "dash_rem")

    left, right = st.columns(2)
    with left:
        section_title("最新导入批次")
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
        section_title("数据质量提醒")
        issues = quality_issue_summary(15)
        if issues.empty:
            st.success("当前导入批次无 error/warning 级异常。")
        else:
            st.dataframe(rename_columns(issues), use_container_width=True, hide_index=True)
            st.caption("可前往「数据质量」查看完整异常明细。")
