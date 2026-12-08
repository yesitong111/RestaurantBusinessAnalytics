# -*- coding: utf-8 -*-
from __future__ import annotations

import pandas as pd
import streamlit as st

from restaurant_analytics.database.db_manager import fetch_all, init_db
from restaurant_analytics.ui_utils import page_header


def render() -> None:
    page_header("数据质量", "展示已导入批次的异常/提示；业务含义问题只标记不擅自改正")
    init_db()

    batches = fetch_all(
        """
        SELECT b.batch_id, b.source_filename, b.status, b.row_count, b.issue_count, b.imported_at,
               s.brand_name, s.store_name
        FROM import_batches b
        LEFT JOIN stores s ON s.store_id = b.store_id
        WHERE b.status = 'imported'
        ORDER BY b.batch_id DESC
        """
    )
    if not batches:
        st.warning("暂无已导入批次。请先到「数据导入」。")
        return

    labels = {
        f"#{r['batch_id']} {r['brand_name']}·{r['store_name']} | {r['source_filename']}": r["batch_id"]
        for r in batches
    }
    choice = st.selectbox("选择批次", list(labels.keys()))
    batch_id = labels[choice]
    batch = next(r for r in batches if r["batch_id"] == batch_id)

    issues = fetch_all(
        """
        SELECT severity, issue_code, sheet_name, source_row, field_name, message, raw_value
        FROM quality_issues WHERE batch_id = ? ORDER BY id
        """,
        (batch_id,),
    )
    idf = pd.DataFrame([dict(x) for x in issues])

    expense_n = fetch_all("SELECT COUNT(*) AS c FROM expense_lines WHERE batch_id=?", (batch_id,))[0]["c"]
    income_n = fetch_all("SELECT COUNT(*) AS c FROM income_daily WHERE batch_id=?", (batch_id,))[0]["c"]
    remit_n = fetch_all("SELECT COUNT(*) AS c FROM income_remittance WHERE batch_id=?", (batch_id,))[0]["c"]

    error_n = int((idf["severity"] == "error").sum()) if not idf.empty else 0
    warn_n = int((idf["severity"] == "warning").sum()) if not idf.empty else 0
    info_n = int((idf["severity"] == "info").sum()) if not idf.empty else 0
    dup_n = int((idf["issue_code"] == "possible_duplicate").sum()) if not idf.empty else 0
    missing_n = (
        int(
            idf["issue_code"]
            .isin(["missing_date", "missing_l1", "income_missing_date", "income_amount_missing"])
            .sum()
        )
        if not idf.empty
        else 0
    )

    total_rows = expense_n + income_n + remit_n
    normal_rows = max(total_rows - error_n, 0)

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("数据总行数", total_rows)
    c2.metric("正常/可入账行", normal_rows)
    c3.metric("异常(error)", error_n)
    c4.metric("缺失相关", missing_n)
    c5.metric("疑似重复", dup_n)
    c6.metric("待确认(warning/info)", warn_n + info_n)
    st.caption(
        f"批次行数记录={batch['row_count']}；支出 {expense_n} / 收入日 {income_n} / 回款 {remit_n}；"
        f"导入时间 {batch['imported_at']}"
    )

    st.subheader("异常与提示明细")
    if idf.empty:
        st.success("该批次没有质量问题记录。")
    else:
        severity = st.multiselect(
            "按级别过滤", ["error", "warning", "info"], default=["error", "warning", "info"]
        )
        view = idf[idf["severity"].isin(severity)] if severity else idf
        st.dataframe(view, use_container_width=True, hide_index=True)

    st.subheader("自动转换说明")
    st.markdown(
        """
- 已自动处理：文本去空格、常见二级目录别名归一、支出空日期向前填充（标记为 info）
- **不会自动修改**：异常偏高金额、业务分类对错、结余口径争议
"""
    )
