# -*- coding: utf-8 -*-
"""Streamlit entry: Multi-Store Restaurant Business Analytics System."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from restaurant_analytics.database.db_manager import init_db
from restaurant_analytics.ui_utils import page_header

st.set_page_config(
    page_title="餐饮经营数据分析系统",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()

page_header(
    "多门店餐饮经营数据分析与可视化系统",
    "独立经营台账分析工具 · 不修改原共享 Excel · V1.0 演示数据可跑通",
)

st.markdown(
    """
### 系统能做什么
1. **导入**月度经营 Excel（支出 / 收入 / 汇总）
2. **校验**日期、金额、目录与重复风险
3. **汇总**多门店登记收入、支出与工作假设结余
4. **追溯**每次导入批次，支持撤销，避免重复累计

### 使用建议
- 日常演示请使用 `data/demo/` 脱敏数据
- 真实副本放在 `data/source_copy/`（只读，默认不入库 Git）
- 左侧进入：**经营总览 / 数据导入 / 数据质量 / 导入历史**

### 当前口径说明
- **登记收入**：收入表日金额（果切店=渠道合计；含收钱吧模板则金额+收钱吧）
- **公司回款**：收入表右侧回款区，单独统计
- **结余(工作假设)**：登记收入 − 支出合计（标注为工作假设，非财务审计结论）
- **不做**：订单量、客单价、毛利、净利（当前台账无对应字段）
"""
)

col1, col2, col3 = st.columns(3)
col1.info("原文件只读保护")
col2.info("预览 → 检查 → 确认导入")
col3.info("批次可撤销，防重复累计")
