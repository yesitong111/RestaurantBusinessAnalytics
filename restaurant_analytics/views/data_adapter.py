# -*- coding: utf-8 -*-
from __future__ import annotations

import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from restaurant_analytics.core.adapter_inspect import STANDARD_FIELDS, inspect_structure
from restaurant_analytics.core.mapping_service import (
    apply_template_to_structure,
    find_template_by_signature,
    list_templates,
    save_template,
    standard_field_options,
)
from restaurant_analytics.database.db_manager import fetch_all, init_db
from restaurant_analytics.ui_utils import empty_state, page_header, section_title

ROOT = Path(__file__).resolve().parents[2]


def render() -> None:
    page_header(
        "数据适配中心",
        "识别 Excel 结构 → 推荐映射 → 人工确认 → 保存模板。系统不会仅凭列名自动定论业务含义。",
    )
    init_db()

    st.info(
        "适配中心用于应对不规范表头与多门店格式差异。"
        "未确认（pending）字段不得直接当作正式指标口径。"
        "美团/闪购等平台字段仅预留，当前不能伪造接入。"
    )

    options = ["上传文件", "测试台账样本"]
    source = st.radio("选择文件", options, horizontal=True)
    work_path = None
    if source == "上传文件":
        up = st.file_uploader("上传 .xlsx", type=["xlsx"], key="adapter_upload")
        if up is not None:
            tmp = Path(tempfile.gettempdir()) / f"rba_adapter_{up.name}"
            tmp.write_bytes(up.getbuffer())
            work_path = tmp
    else:
        test_dir = ROOT / "data" / "test_ledgers"
        files = sorted(test_dir.glob("*.xlsx")) if test_dir.exists() else []
        if not files:
            empty_state("未找到测试台账", "请先运行 scripts/generate_demo_data.py")
            return
        pick = st.selectbox("选择样本", files, format_func=lambda p: p.name)
        work_path = Path(pick)

    if work_path is None:
        empty_state("请选择要分析的 Excel", "不会修改原始文件。")
        _show_saved_templates()
        return

    structure = inspect_structure(work_path)
    existing = find_template_by_signature(structure["workbook_signature"])
    if existing:
        st.success(f"发现已确认模板：{existing['template_name']}（id={existing['template_id']}）")
        if st.checkbox("套用该模板到当前识别结果", value=True):
            structure = apply_template_to_structure(structure, existing)
            if structure.get("signature_warning"):
                st.warning(structure["signature_warning"])

    st.write(
        {
            "文件名": structure["filename"],
            "指纹": structure["sha256"][:16] + "…",
            "大小": structure["size_bytes"],
            "工作簿签名": structure["workbook_signature"],
            "解析版本": structure["parser_version"],
        }
    )

    section_title("Sheet 结构识别")
    for sheet in structure["sheets"]:
        with st.expander(
            f"{sheet['sheet_name']}｜列 {len(sheet['headers'])}｜公式 {sheet['formula_count']}｜合并 {sheet['merged_count']}",
            expanded=(sheet["sheet_name"] in {"支出", "收入"}),
        ):
            st.caption(f"表头行索引：{sheet['header_row_index']}｜签名：{sheet['header_signature']}")
            if sheet["merged_cells"]:
                st.caption("合并单元格示例：" + ", ".join(sheet["merged_cells"][:8]))
            st.dataframe(
                pd.DataFrame(sheet["preview_rows"]),
                use_container_width=True,
                hide_index=True,
            )

            edited = []
            for col in sheet["columns"]:
                c1, c2, c3, c4 = st.columns([2.2, 2.2, 1.2, 1.4])
                c1.markdown(f"**{col['original_column_name']}**")
                c1.caption("样例：" + " / ".join(col.get("sample_values") or [])[:120])
                field_opts = standard_field_options()
                labels = [x[1] for x in field_opts]
                values = [x[0] for x in field_opts]
                default_field = col.get("recommended_field") or ""
                try:
                    dix = values.index(default_field)
                except ValueError:
                    dix = 0
                chosen_label = c2.selectbox(
                    "标准字段",
                    labels,
                    index=dix,
                    key=f"map_{sheet['sheet_name']}_{col['column_index']}",
                )
                chosen = values[labels.index(chosen_label)]
                status = c3.selectbox(
                    "状态",
                    ["pending", "recommended", "confirmed", "ignored"],
                    index=["pending", "recommended", "confirmed", "ignored"].index(
                        col.get("mapping_status") or "pending"
                    ),
                    key=f"st_{sheet['sheet_name']}_{col['column_index']}",
                )
                c4.caption(f"置信 {col.get('confidence')}")
                edited.append(
                    {
                        "source_sheet": sheet["sheet_name"],
                        "original_column_name": col["original_column_name"],
                        "column_index": col["column_index"],
                        "sample_values": col.get("sample_values"),
                        "standard_field": chosen or None,
                        "mapping_status": status,
                        "confidence": col.get("confidence"),
                        "notes": "",
                    }
                )
            sheet["edited_fields"] = edited

    section_title("保存映射模板")
    from restaurant_analytics.database.db_manager import format_store_label

    stores = fetch_all("SELECT store_code, brand_name, store_name FROM stores ORDER BY store_id")
    store_labels = ["（通用）"] + [
        f"{format_store_label(s['brand_name'], s['store_name'])}（{s['store_code']}）" for s in stores
    ]
    store_codes = [None] + [s["store_code"] for s in stores]
    name = st.text_input("模板名称", value=f"{structure['filename']}_映射")
    si = st.selectbox("关联门店（可选）", list(range(len(store_labels))), format_func=lambda i: store_labels[i])
    confirm_tpl = st.checkbox("我已人工确认上述映射，标记为已确认模板", value=False)
    notes = st.text_area("备注", value="推荐映射仅供参考，以人工确认为准。")

    if st.button("保存模板", type="primary"):
        fields = []
        for sheet in structure["sheets"]:
            fields.extend(sheet.get("edited_fields") or [])
        try:
            tid = save_template(
                template_name=name,
                header_signature=structure["workbook_signature"],
                fields=fields,
                store_code=store_codes[si],
                sheet_hints={"sheets": structure["sheet_names"]},
                notes=notes,
                confirmed=confirm_tpl,
            )
            st.success(f"已保存模板 id={tid}（confirmed={confirm_tpl}）")
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

    with st.expander("标准字段说明"):
        st.dataframe(
            pd.DataFrame([{"字段": k, "含义": v} for k, v in STANDARD_FIELDS.items()]),
            use_container_width=True,
            hide_index=True,
        )

    _show_saved_templates()


def _show_saved_templates() -> None:
    section_title("已保存模板")
    tpls = list_templates()
    if not tpls:
        st.caption("暂无模板。")
        return
    st.dataframe(pd.DataFrame(tpls), use_container_width=True, hide_index=True)
