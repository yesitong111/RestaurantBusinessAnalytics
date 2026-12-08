# -*- coding: utf-8 -*-
from __future__ import annotations

import pandas as pd
import streamlit as st

from restaurant_analytics.database.db_manager import execute, fetch_all, format_store_label, init_db
from restaurant_analytics.ui_utils import empty_state, page_header, rename_columns, status_tag


def render() -> None:
    page_header(
        "数据质量",
        "按 Error / Warning / Info / Assumption 分级；可查看原值与建议；不自动改业务金额",
    )
    init_db()

    batches = fetch_all(
        """
        SELECT b.batch_id, b.source_filename, b.status, b.row_count, b.issue_count,
               b.error_count, b.warning_count, b.imported_at,
               s.brand_name, s.store_name
        FROM import_batches b
        LEFT JOIN stores s ON s.store_id = b.store_id
        WHERE b.status = 'imported'
        ORDER BY b.batch_id DESC
        """
    )
    if not batches:
        empty_state("暂无已导入批次", "请先到「数据导入」。")
        return

    labels = {
        f"#{r['batch_id']} {format_store_label(r['brand_name'], r['store_name'])} | {r['source_filename']}": r[
            "batch_id"
        ]
        for r in batches
    }
    choice = st.selectbox("选择批次", list(labels.keys()))
    batch_id = labels[choice]
    batch = next(r for r in batches if r["batch_id"] == batch_id)

    issues = fetch_all(
        """
        SELECT id, severity, issue_code, sheet_name, source_row, field_name, message,
               raw_value, normalized_value, suggestion, resolution_status
        FROM quality_issues WHERE batch_id = ? ORDER BY id
        """,
        (batch_id,),
    )
    idf = pd.DataFrame([dict(x) for x in issues])

    expense_n = fetch_all("SELECT COUNT(*) AS c FROM expense_lines WHERE batch_id=?", (batch_id,))[0]["c"]
    income_n = fetch_all("SELECT COUNT(*) AS c FROM income_daily WHERE batch_id=?", (batch_id,))[0]["c"]
    remit_n = fetch_all("SELECT COUNT(*) AS c FROM income_remittance WHERE batch_id=?", (batch_id,))[0]["c"]

    def count_sev(sev: str) -> int:
        if idf.empty:
            return 0
        return int((idf["severity"] == sev).sum())

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("数据总行数", expense_n + income_n + remit_n)
    c2.metric("Error", count_sev("error"))
    c3.metric("Warning", count_sev("warning"))
    c4.metric("Info", count_sev("info"))
    c5.metric("Assumption", count_sev("assumption"))
    st.caption(f"导入时间 {batch['imported_at']}｜批次 issue_count(仅 error+warning)={batch['issue_count']}")

    st.subheader("异常与提示明细")
    if idf.empty:
        st.success("该批次没有质量问题记录。")
    else:
        severity = st.multiselect(
            "按级别过滤",
            ["error", "warning", "info", "assumption"],
            default=["error", "warning"],
        )
        view = idf[idf["severity"].isin(severity)] if severity else idf
        st.markdown(
            " ".join(status_tag(s) for s in sorted(view["severity"].unique())),
            unsafe_allow_html=True,
        )
        st.dataframe(rename_columns(view), use_container_width=True, hide_index=True)

        st.subheader("人工确认处理状态")
        open_ids = []
        if "id" in view.columns and "resolution_status" in view.columns:
            open_ids = view[view["resolution_status"].fillna("open") == "open"]["id"].tolist()
        if open_ids:
            pick = st.multiselect("选择要标记为已确认的问题 ID", open_ids)
            if st.button("标记为已确认（acknowledged）") and pick:
                for i in pick:
                    execute(
                        "UPDATE quality_issues SET resolution_status='acknowledged' WHERE id=?",
                        (int(i),),
                    )
                st.success(f"已更新 {len(pick)} 条")
                st.rerun()

    st.markdown(
        """
        **处理原则**
        - Error：默认阻断正式导入  
        - Warning：可导入但需可见  
        - Info / Assumption：如日期前向填充，属声明假设，不是严重错误  
        - 系统不自动改写业务含义不清的金额  
        """
    )
