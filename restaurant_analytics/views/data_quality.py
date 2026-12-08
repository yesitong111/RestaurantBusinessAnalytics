# -*- coding: utf-8 -*-
from __future__ import annotations

import pandas as pd
import streamlit as st

from restaurant_analytics.database.db_manager import fetch_all, init_db
from restaurant_analytics.ui_utils import empty_state, page_header, rename_columns, status_tag


def render() -> None:
    page_header("数据质量", "缺失/格式/重复/未知分类等异常可查看详情；不自动改业务金额")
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
        empty_state("暂无已导入批次", "请先到「数据导入」。")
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

    def count_code(*codes):
        if idf.empty:
            return 0
        return int(idf["issue_code"].isin(codes).sum())

    error_n = int((idf["severity"] == "error").sum()) if not idf.empty else 0
    warn_n = int((idf["severity"] == "warning").sum()) if not idf.empty else 0
    info_n = int((idf["severity"] == "info").sum()) if not idf.empty else 0

    total_rows = expense_n + income_n + remit_n
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("数据总行数", total_rows)
    c2.metric("异常(error)", error_n)
    c3.metric("缺失相关", count_code("missing_date", "missing_l1", "income_missing_date", "income_amount_missing"))
    c4.metric("疑似重复", count_code("possible_duplicate"))
    c5.metric("未知/异常分类", count_code("unexpected_l1"))
    c6.metric("待确认", warn_n + info_n)

    st.caption(
        f"金额无法解析 / 负数：{count_code('amount_invalid','negative_amount')}；"
        f"日期填充提示：{count_code('date_forward_filled')}；"
        f"模板未知：{count_code('unknown_income_template')}；"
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
        # show tags in caption sample
        st.markdown(
            " ".join(status_tag(s) for s in sorted(view["severity"].unique())),
            unsafe_allow_html=True,
        )
        st.dataframe(rename_columns(view), use_container_width=True, hide_index=True)

    st.markdown(
        """
        **处理原则**
        - 可自动：去空格、常见二级目录别名、日期前向填充（标记 info）
        - 不自动：金额高低异常、业务分类对错、结余口径争议
        """
    )
