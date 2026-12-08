# -*- coding: utf-8 -*-
"""V1.2 Streamlit entry with grouped navigation and mode-aware data paths."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from restaurant_analytics.config import get_data_mode, is_demo_mode, mode_label
from restaurant_analytics.core.import_service import ensure_demo_showcase_data
from restaurant_analytics.database.db_manager import init_db
from restaurant_analytics.views import (
    dashboard,
    data_adapter,
    data_import,
    data_quality,
    data_sources,
    db_admin,
    expense_analysis,
    import_history,
    income_analysis,
    metrics_glossary,
    monthly_brief,
    store_analysis,
)

st.set_page_config(
    page_title="餐饮经营数据分析系统",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()

# Demo mode: auto-load showcase ledgers once so every module has data on first open.
if is_demo_mode():
    seeded = ensure_demo_showcase_data()
    if seeded and "rba_demo_seeded_notice" not in st.session_state:
        st.session_state["rba_demo_seeded_notice"] = len(seeded)

with st.sidebar:
    st.caption(f"数据环境：{mode_label()}")
    st.caption(f"mode=`{get_data_mode()}` · V1.3")
    if is_demo_mode():
        st.caption("已自动装载脱敏测试台账")

pages = {
    "经营分析": [
        st.Page(dashboard.render, title="经营总览", icon="📊", default=True, url_path="dashboard"),
        st.Page(store_analysis.render, title="门店分析", icon="🏪", url_path="store-analysis"),
        st.Page(income_analysis.render, title="收入分析", icon="📈", url_path="income-analysis"),
        st.Page(expense_analysis.render, title="支出分析", icon="💸", url_path="expense-analysis"),
        st.Page(monthly_brief.render, title="月度经营简报", icon="📄", url_path="monthly-brief"),
    ],
    "数据管理": [
        st.Page(data_adapter.render, title="数据适配中心", icon="🧩", url_path="data-adapter"),
        st.Page(data_import.render, title="数据导入", icon="📥", url_path="data-import"),
        st.Page(data_quality.render, title="数据质量", icon="🧹", url_path="data-quality"),
        st.Page(import_history.render, title="导入历史", icon="🗂️", url_path="import-history"),
        st.Page(data_sources.render, title="数据来源管理", icon="📡", url_path="data-sources"),
        st.Page(db_admin.render, title="数据库备份", icon="💾", url_path="db-admin"),
    ],
    "系统说明": [
        st.Page(metrics_glossary.render, title="指标口径说明", icon="📘", url_path="metrics-glossary"),
    ],
}

pg = st.navigation(pages, position="sidebar")
pg.run()
