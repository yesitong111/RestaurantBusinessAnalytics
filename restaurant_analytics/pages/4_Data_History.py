# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from restaurant_analytics.core.analytics import load_expense_frame, load_income_frame
from restaurant_analytics.core.import_service import list_batches, revoke_batch
from restaurant_analytics.database.db_manager import init_db
from restaurant_analytics.ui_utils import page_header

st.set_page_config(page_title="导入历史", layout="wide")
page_header("导入历史与批次管理", "保留批次指纹与状态；撤销后不再计入看板，避免重复累计")

init_db()

batches = list_batches()
if not batches:
    st.info("暂无导入记录。")
    st.stop()

df = pd.DataFrame(batches)
show_cols = [
    "batch_id",
    "store_label",
    "source_filename",
    "period_label",
    "coverage_start",
    "coverage_end",
    "row_count",
    "issue_count",
    "status",
    "imported_at",
    "file_sha256",
]
st.dataframe(df[show_cols], use_container_width=True, hide_index=True)

st.subheader("撤销导入")
active = df[df["status"] == "imported"]
if active.empty:
    st.caption("没有可撤销的已导入批次。")
else:
    options = {
        f"#{int(r.batch_id)} | {r.store_label} | {r.source_filename}": int(r.batch_id)
        for _, r in active.iterrows()
    }
    pick = st.selectbox("选择要撤销的批次", list(options.keys()))
    if st.button("确认撤销该批次", type="secondary"):
        revoke_batch(options[pick])
        st.success("已撤销。看板将不再统计该批次。")
        st.rerun()

st.subheader("导出汇总（脱敏演示环境可用）")
expense = load_expense_frame()
income = load_income_frame()
export_dir = ROOT / "data" / "exports"
export_dir.mkdir(parents=True, exist_ok=True)

if st.button("导出当前有效数据为 CSV"):
    stamp = pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
    exp_path = export_dir / f"expense_export_{stamp}.csv"
    inc_path = export_dir / f"income_export_{stamp}.csv"
    expense.to_csv(exp_path, index=False, encoding="utf-8-sig")
    income.to_csv(inc_path, index=False, encoding="utf-8-sig")
    st.success(f"已导出到 data/exports/\n- {exp_path.name}\n- {inc_path.name}")
    st.caption("导出来源=当前 status=imported 批次；生成时间已写入文件名。")
