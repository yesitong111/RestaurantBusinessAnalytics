"""
多门店餐饮经营数据分析与可视化系统 — Streamlit 入口（骨架）

在完成原始 Excel 结构分析并实现导入/看板模块前，本文件仅作为占位入口。
"""

import streamlit as st

st.set_page_config(
    page_title="餐饮经营数据分析系统",
    page_icon="📊",
    layout="wide",
)

st.title("多门店餐饮经营数据分析与可视化系统")
st.caption("V1.0 骨架阶段 · 等待原始 Excel 副本分析")

st.info(
    "请将 Excel 独立副本放入 `data/source_copy/`，"
    "系统将先输出《原始Excel数据结构分析报告》，再开始字段设计与功能开发。"
)

st.markdown(
    """
### 本阶段不会做的事
- 不假设业务字段
- 不伪造营业额 / 订单量
- 不接入美团、闪购、点桌码 API
- 不修改原共享 Excel
"""
)
