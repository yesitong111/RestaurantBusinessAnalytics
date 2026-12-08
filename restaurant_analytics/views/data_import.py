# -*- coding: utf-8 -*-
from __future__ import annotations

import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from restaurant_analytics.core.excel_reader import inspect_workbook, read_sheet_matrix
from restaurant_analytics.core.import_service import confirm_import, preview_import
from restaurant_analytics.database.db_manager import fetch_all, init_db
from restaurant_analytics.ui_utils import page_header

ROOT = Path(__file__).resolve().parents[2]


def render() -> None:
    page_header("数据导入", "预览 → 检查 → 确认导入；不直接覆盖数据库；不修改真实源文件")
    init_db()

    stores = fetch_all(
        "SELECT store_code, brand_name, store_name, business_type FROM stores ORDER BY store_id"
    )
    store_map = {
        f"{r['brand_name']}·{r['store_name']}（{r['store_code']}）": r["store_code"] for r in stores
    }

    demo_dir = ROOT / "data" / "demo"
    demo_files = sorted(demo_dir.glob("demo_*.xlsx")) if demo_dir.exists() else []

    source = st.radio("选择数据来源", ["上传文件", "演示数据目录"], horizontal=True)
    uploaded = None
    selected_demo = None
    if source == "上传文件":
        uploaded = st.file_uploader("上传 .xlsx 台账", type=["xlsx"])
    else:
        selected_demo = st.selectbox(
            "选择演示文件",
            options=demo_files,
            format_func=lambda p: p.name if p else "",
        )

    work_path = None
    if uploaded is not None:
        tmp = Path(tempfile.gettempdir()) / f"rba_upload_{uploaded.name}"
        tmp.write_bytes(uploaded.getbuffer())
        work_path = tmp
    elif selected_demo is not None:
        work_path = Path(selected_demo)

    if work_path is None:
        st.info("请先选择文件。演示请用 data/demo；真实副本仅本地只读分析，默认不进 Git。")
        return

    info = inspect_workbook(work_path)
    st.subheader("文件信息")
    c1, c2, c3, c4 = st.columns(4)
    c1.write(f"文件名：{info.filename}")
    c2.write(f"大小：{info.size_bytes:,} bytes")
    c3.write(f"Sheet数：{len(info.sheet_names)}")
    c4.write(f"公式单元格：{sum(len(v) for v in info.formulas_by_sheet.values())}")
    st.code(info.sha256, language=None)

    selected_sheets = st.multiselect(
        "选择要预览的 Sheet",
        info.sheet_names,
        default=[s for s in ["支出", "收入", "汇总"] if s in info.sheet_names],
    )
    for sheet in selected_sheets:
        with st.expander(f"预览原始数据：{sheet}", expanded=(sheet == "支出")):
            df = read_sheet_matrix(work_path, sheet)
            st.dataframe(df.head(30), use_container_width=True)

    st.divider()
    st.subheader("字段识别与门店确认")
    preview = preview_import(work_path)
    guess = preview.get("store_code_guess")
    default_label = next((label for label, code in store_map.items() if code == guess), None)
    store_label = st.selectbox(
        "导入归属门店",
        options=list(store_map.keys()),
        index=(list(store_map.keys()).index(default_label) if default_label else 0),
    )
    store_code = store_map[store_label]

    st.write(
        {
            "识别收入版式": preview["parsed"]["income_template"],
            "覆盖日期": f"{preview['parsed'].get('coverage_start')} ~ {preview['parsed'].get('coverage_end')}",
            "期间": preview["parsed"].get("period_label"),
            "支出行数": len(preview["parsed"]["expense_rows"]),
            "收入日行数": len(preview["parsed"]["income_rows"]),
            "回款行数": len(preview["parsed"]["remit_rows"]),
            "预览指标": preview["metrics"],
        }
    )

    if preview["duplicate_batches"]:
        st.error("检测到相同文件指纹的历史批次。请先在导入历史中撤销旧批次。")
        st.dataframe(pd.DataFrame(preview["duplicate_batches"]), use_container_width=True)

    st.subheader("数据检查结果")
    issues = preview["issues"]
    if not issues:
        st.success("未发现异常（或仅有可通过的提示）。")
    else:
        st.dataframe(pd.DataFrame(issues), use_container_width=True, hide_index=True)

    replace = st.checkbox("若同门店同月份已有导入批次，先撤销旧批次再导入", value=False)
    if st.button("确认导入数据库", type="primary"):
        try:
            result = confirm_import(work_path, store_code=store_code, replace_same_period=replace)
            st.success(f"导入成功，batch_id={result['batch_id']}，异常记录 {result['issue_count']} 条")
            st.json(result["metrics"])
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))
