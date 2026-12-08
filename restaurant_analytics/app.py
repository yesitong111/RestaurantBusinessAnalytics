# -*- coding: utf-8 -*-
"""V1.2 Streamlit entry with grouped navigation and mode-aware data paths."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from restaurant_analytics.config import get_data_mode, mode_label
from restaurant_analytics.database.db_manager import init_db
from restaurant_analytics.views import (
    dashboard,
    data_import,
    data_quality,
    db_admin,
    expense_analysis,
    import_history,
    income_analysis,
    metrics_glossary,
    store_analysis,
)

st.set_page_config(
    page_title="餐饮经营数据分析系统",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()

with st.sidebar:
    st.caption(f"数据环境：{mode_label()}")
    st.caption(f"mode=`{get_data_mode()}` · V1.2")

pages = {
    "经营分析": [
        st.Page(dashboard.render, title="经营总览", icon="📊", default=True, url_path="dashboard"),
        st.Page(store_analysis.render, title="门店分析", icon="🏪", url_path="store-analysis"),
        st.Page(income_analysis.render, title="收入分析", icon="📈", url_path="income-analysis"),
        st.Page(expense_analysis.render, title="支出分析", icon="💸", url_path="expense-analysis"),
    ],
    "数据管理": [
        st.Page(data_import.render, title="数据导入", icon="📥", url_path="data-import"),
        st.Page(data_quality.render, title="数据质量", icon="🧹", url_path="data-quality"),
        st.Page(import_history.render, title="导入历史", icon="🗂️", url_path="import-history"),
        st.Page(db_admin.render, title="数据库备份", icon="💾", url_path="db-admin"),
    ],
    "系统说明": [
        st.Page(metrics_glossary.render, title="指标口径说明", icon="📘", url_path="metrics-glossary"),
    ],
}

pg = st.navigation(pages, position="sidebar")
pg.run()
