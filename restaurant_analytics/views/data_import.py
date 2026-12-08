# -*- coding: utf-8 -*-
from __future__ import annotations

import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from restaurant_analytics.config import is_demo_mode
from restaurant_analytics.core.excel_reader import inspect_workbook, read_sheet_matrix
from restaurant_analytics.core.data_validator import summarize_issue_levels
from restaurant_analytics.core.import_service import confirm_import, preview_import
from restaurant_analytics.core.mapping_service import list_templates
from restaurant_analytics.database.db_manager import fetch_all, format_store_label, init_db
from restaurant_analytics.ui_utils import empty_state, page_header, rename_columns

ROOT = Path(__file__).resolve().parents[2]

FIELD_MAP_NOTES = """
**字段映射说明（只读，按台账结构识别）**
- 支出表：日期 / 一级目录 / 二级目录 / 金额 / 备注
- 收入表模板：
  - fruit_channels：美团/淘宝/京东/其他 → 登记收入
  - simple_total：金额列 → 登记收入
  - total_plus_sqb：金额 + 收钱吧 → 登记收入
- 回款区：单独写入公司回款，不与登记收入合并
"""

SAMPLE_HINT = """
**推荐练习导入顺序（脱敏样本）**
1. `练习_果切门店A_2026年11月.xlsx` → 门店选「果切门店A」
2. `练习_米线门店A_2026年11月.xlsx` → 门店选「米线门店A」
3. `练习_米线门店B_2026年11月.xlsx` → 门店选「米线门店B」（与果切门店A不是同一家）
"""


def _list_sample_files() -> list[Path]:
    dirs = [
        ROOT / "data" / "test_ledgers",
        ROOT / "data" / "samples",
        ROOT / "data" / "demo",
    ]
    files: list[Path] = []
    for d in dirs:
        if not d.exists():
            continue
        files.extend(sorted(d.glob("测试_*.xlsx")))
        files.extend(sorted(d.glob("练习_*.xlsx")))
        files.extend(sorted(d.glob("demo_*.xlsx")))
    seen = set()
    out = []
    for p in files:
        if p.name in seen:
            continue
        seen.add(p.name)
        out.append(p)
    return out


def render() -> None:
    page_header(
        "数据导入",
        "上传 → 预览 → 检查 → 确认导入；不会直接覆盖数据库；不会自动读取 source_copy",
    )
    init_db()

    st.markdown(
        """
        **上传说明**
        - 支持 `.xlsx` 月度台账（含 支出 / 收入 / 汇总）
        - 请使用副本，不要上传正在共用编辑的原共享表
        - 可用「练习样本（脱敏）」先把系统跑通；真实模式也不会自动读 `data/source_copy`
        """
    )
    st.info(FIELD_MAP_NOTES)
    st.markdown(SAMPLE_HINT)

    stores = fetch_all(
        "SELECT store_code, brand_name, store_name, business_type FROM stores ORDER BY store_id"
    )
    store_map = {
        f"{format_store_label(r['brand_name'], r['store_name'])}（{r['store_code']}）": r["store_code"]
        for r in stores
    }

    sample_files = _list_sample_files()
    options = ["上传文件", "练习样本（脱敏）"]
    if is_demo_mode() and (ROOT / "data" / "demo").exists():
        # keep alias for demo users
        pass
    source = st.radio("选择数据来源", options, horizontal=True)

    uploaded = None
    selected_sample = None
    if source == "上传文件":
        uploaded = st.file_uploader("上传 .xlsx 台账", type=["xlsx"])
    else:
        if not sample_files:
            empty_state(
                "未找到练习样本",
                "请先运行：python scripts/generate_demo_data.py",
            )
            return
        selected_sample = st.selectbox(
            "选择练习样本文件",
            options=sample_files,
            format_func=lambda p: p.name if p else "",
        )
        st.caption(f"文件路径：{selected_sample}")

    work_path = None
    if uploaded is not None:
        tmp = Path(tempfile.gettempdir()) / f"rba_upload_{uploaded.name}"
        tmp.write_bytes(uploaded.getbuffer())
        work_path = tmp
    elif selected_sample is not None:
        work_path = Path(selected_sample)

    if work_path is None:
        empty_state(
            "请先选择文件",
            "推荐：选择「练习样本（脱敏）」导入 1～2 个文件后，再去经营总览查看。",
        )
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
        with st.expander(f"预览：{sheet}", expanded=(sheet == "支出")):
            st.dataframe(read_sheet_matrix(work_path, sheet).head(30), use_container_width=True)

    st.divider()
    st.subheader("识别结果与门店确认")

    tpls = list_templates()
    confirmed = [t for t in tpls if t.get("confirmed")]
    tpl_options = ["自动（有已确认签名模板则使用，否则旧三模板）", "强制旧版三模板解析"]
    tpl_ids: list[int | None] = [None, None]
    for t in confirmed:
        tpl_options.append(
            f"#{t['template_id']} v{t.get('version') or 1} {t['template_name']}"
        )
        tpl_ids.append(int(t["template_id"]))
    tpl_choice = st.selectbox("解析方式 / 映射模板", tpl_options, index=0)
    force_legacy = tpl_choice.startswith("强制旧版")
    mapping_template_id = None
    if tpl_choice.startswith("#"):
        mapping_template_id = tpl_ids[tpl_options.index(tpl_choice)]

    preview = preview_import(
        work_path,
        mapping_template_id=mapping_template_id,
        force_legacy=force_legacy,
    )
    guess = preview.get("store_code_guess")
    default_label = next((label for label, code in store_map.items() if code == guess), None)
    store_label = st.selectbox(
        "导入归属门店（不可猜测时请手动选择）",
        options=list(store_map.keys()),
        index=(list(store_map.keys()).index(default_label) if default_label else 0),
    )
    store_code = store_map[store_label]

    st.write(
        {
            "解析模式": preview.get("parser_mode"),
            "映射模板": preview.get("mapping_template_name") or "（未使用）",
            "模板版本": preview.get("mapping_template_version"),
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
        st.error("检测到相同文件指纹的历史批次。相同内容不能重复累计。")
        st.dataframe(pd.DataFrame(preview["duplicate_batches"]), use_container_width=True)
    if preview.get("content_changed_batches"):
        st.warning("检测到同名文件但内容指纹已变化（可能是修正后再上传）。请使用「替换同店同期间」。")
        st.dataframe(pd.DataFrame(preview["content_changed_batches"]), use_container_width=True)

    st.subheader("数据检查结果")
    issues = preview["issues"]
    levels = summarize_issue_levels(issues)
    st.write(
        {
            "阻断 error": levels.get("error", 0),
            "警告 warning": levels.get("warning", 0),
            "提示 info": levels.get("info", 0),
            "工作假设 assumption": levels.get("assumption", 0),
        }
    )
    if not issues:
        st.success("未发现异常（或仅有可通过的提示）。")
    else:
        st.dataframe(rename_columns(pd.DataFrame(issues)), use_container_width=True, hide_index=True)
        st.caption("日期前向填充记为 assumption，不是阻断错误。业务含义问题不会被自动改正。")

    st.subheader("导入策略（防同月重复累计）")
    strategy_label = st.radio(
        "选择策略",
        [
            "新增期间（append_new_period）",
            "替换同店同期间（replace_store_period）",
            "取消导入（cancel）",
        ],
        index=0,
    )
    strategy_map = {
        "新增期间（append_new_period）": "append_new_period",
        "替换同店同期间（replace_store_period）": "replace_store_period",
        "取消导入（cancel）": "cancel",
    }
    import_strategy = strategy_map[strategy_label]
    st.caption(
        "若同店同月已有数据且你上传的是修正版，必须选「替换」，否则系统会拒绝静默追加。"
    )
    if import_strategy == "replace_store_period":
        st.warning(
            "替换将先撤销该门店该期间旧批次，再写入新批次；操作会记入审计日志，且可从备份恢复。"
        )

    allow_errors = st.checkbox(
        "强制导入（存在阻断级 error 时仍写入，不推荐）",
        value=False,
    )
    confirm = st.checkbox("我已核对预览、质量分级与导入策略，确认写入当前模式数据库", value=False)

    st.subheader("导入前影响预览")
    st.write(
        {
            "门店": store_label,
            "期间": preview["parsed"].get("period_label"),
            "策略": import_strategy,
            "预计写入行数": len(preview["parsed"]["expense_rows"])
            + len(preview["parsed"]["income_rows"])
            + len(preview["parsed"]["remit_rows"]),
            "预览指标": preview["metrics"],
            "阻断错误数": levels.get("error", 0),
        }
    )

    if st.button("确认导入数据库", type="primary", disabled=not confirm or import_strategy == "cancel"):
        try:
            result = confirm_import(
                work_path,
                store_code=store_code,
                import_strategy=import_strategy,
                allow_blocking_errors=allow_errors,
                mapping_template_id=mapping_template_id or preview.get("mapping_template_id"),
                force_legacy=force_legacy,
            )
            st.success(
                f"导入成功：batch_id={result['batch_id']}；"
                f"strategy={result.get('import_strategy')}；"
                f"error/warning={result['issue_count']}"
            )
            st.json({"metrics": result["metrics"], "issue_levels": result.get("issue_levels")})
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))
