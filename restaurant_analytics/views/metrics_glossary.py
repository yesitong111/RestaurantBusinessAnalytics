# -*- coding: utf-8 -*-
from __future__ import annotations

from pathlib import Path

import streamlit as st

from restaurant_analytics.ui_utils import page_header

ROOT = Path(__file__).resolve().parents[2]


def render() -> None:
    page_header("指标口径说明", "与 docs/metrics_dictionary.md 保持一致 · 禁止展示无依据假指标")
    path = ROOT / "docs" / "metrics_dictionary.md"
    if path.exists():
        st.markdown(path.read_text(encoding="utf-8"))
    else:
        st.warning("未找到 docs/metrics_dictionary.md")

    st.divider()
    st.markdown(
        """
### V1.2 产品取舍
- 主 KPI：登记收入、公司回款、支出合计、覆盖门店数
- 不把收入−支出称为净利润
- 演示模式与本地真实模式数据库隔离
- 真实 Excel 仅可本地手动导入，不进 GitHub
"""
    )
