# -*- coding: utf-8 -*-
from __future__ import annotations

from pathlib import Path

import streamlit as st

from restaurant_analytics.ui_utils import page_header

ROOT = Path(__file__).resolve().parents[2]


def render() -> None:
    page_header("指标口径说明", "明确工作假设与不可计算项，避免面试官误解演示金额")
    path = ROOT / "docs" / "metrics_dictionary.md"
    if path.exists():
        st.markdown(path.read_text(encoding="utf-8"))
    else:
        st.warning("未找到 docs/metrics_dictionary.md")

    st.divider()
    st.markdown(
        """
### 产品设计取舍（摘要）
- 主 KPI 只展示：登记收入、公司回款、支出合计、已导入门店数
- **不**把收入−支出称为净利润
- **不**跨模板假装口径完全一致
- **不**在无订单字段时展示客单价
- **不**在无库存配方时计算毛利
"""
    )
