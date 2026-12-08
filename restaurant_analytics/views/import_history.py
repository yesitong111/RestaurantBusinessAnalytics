# -*- coding: utf-8 -*-
from __future__ import annotations

import pandas as pd
import streamlit as st

from restaurant_analytics.core.analytics import load_expense_frame, load_income_frame
from restaurant_analytics.core.import_service import batch_impact, list_batches, revoke_batch
from restaurant_analytics.database.db_manager import fetch_all, init_db
from restaurant_analytics.ui_utils import empty_state, export_csv_button, page_header, rename_columns


def render() -> None:
    page_header("导入历史", "批次指纹与状态追溯；撤销前二次确认并写入操作日志")
    init_db()

    batches = list_batches()
    if not batches:
        empty_state("暂无导入记录")
        return

    df = pd.DataFrame(batches)
    show_cols = [
        "batch_id",
        "store_label",
        "source_filename",
        "data_type",
        "period_label",
        "coverage_start",
        "coverage_end",
        "row_count",
        "issue_count",
        "status",
        "imported_at",
        "file_sha256",
    ]
    st.dataframe(rename_columns(df[show_cols]), use_container_width=True, hide_index=True)

    st.subheader("撤销导入（二次确认）")
    active = df[df["status"] == "imported"]
    if active.empty:
        st.caption("没有可撤销的已导入批次。")
    else:
        options = {
            f"#{int(r.batch_id)} | {r.store_label} | {r.source_filename}": int(r.batch_id)
            for _, r in active.iterrows()
        }
        pick = st.selectbox("选择要撤销的批次", list(options.keys()))
        batch_id = options[pick]
        impact = batch_impact(batch_id)
        st.warning(
            f"""
即将撤销批次 **#{batch_id}**  
- 文件：{impact.get('source_filename')}  
- 门店：{impact.get('store_label')}  
- 覆盖日期：{impact.get('coverage_start')} ~ {impact.get('coverage_end')}  
- 影响明细行：支出 {impact.get('expense_rows')} / 收入 {impact.get('income_rows')} / 回款 {impact.get('remit_rows')}（合计 {impact.get('total_fact_rows')}）  
- 撤销后：该批次不再计入看板统计；原始明细仍保留在库中但随批次失效；操作写入 operation_logs。
"""
        )
        confirm = st.checkbox("我已了解影响范围，确认撤销该批次", value=False, key="revoke_confirm")
        if st.button("确认撤销该批次", type="secondary", disabled=not confirm):
            revoke_batch(batch_id)
            st.success("已撤销。看板将不再统计该批次。")
            st.rerun()

    st.subheader("操作日志（最近 20 条）")
    logs = fetch_all(
        "SELECT id, action, batch_id, detail, created_at FROM operation_logs ORDER BY id DESC LIMIT 20"
    )
    if logs:
        st.dataframe(pd.DataFrame([dict(x) for x in logs]), use_container_width=True, hide_index=True)
    else:
        st.caption("暂无操作日志。")

    st.subheader("导出当前有效汇总")
    expense = load_expense_frame()
    income = load_income_frame()
    export_csv_button(expense, "history_expense", "hist_exp")
    export_csv_button(income, "history_income", "hist_inc")
