# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path
from typing import Optional

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from restaurant_analytics.config import (
    COLUMN_LABELS,
    KPI_HELP,
    is_demo_mode,
    mode_label,
)

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="DM Sans, Noto Sans SC, Segoe UI, sans-serif", color="#0F172A", size=12),
    margin=dict(l=24, r=16, t=48, b=24),
    hoverlabel=dict(bgcolor="white", font_size=12),
    colorway=["#0F766E", "#2563EB", "#D97706", "#7C3AED", "#0891B2", "#DC2626"],
)

COLORS = {
    "primary": "#0F766E",
    "secondary": "#2563EB",
    "accent": "#D97706",
    "muted": "#64748B",
    "danger": "#DC2626",
    "success": "#059669",
    "card": "#FFFFFF",
    "bg": "#F5F7FA",
    "border": "#E5E7EB",
}


def inject_css() -> None:
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Noto+Sans+SC:wght@400;500;700&display=swap');
        html, body, [class*="css"] {{ font-family: 'DM Sans', 'Noto Sans SC', 'Segoe UI', sans-serif; }}
        .stApp {{ background: {COLORS['bg']}; }}
        section[data-testid="stSidebar"] {{
            background: {COLORS['card']};
            border-right: 1px solid {COLORS['border']};
        }}
        .block-container {{ padding-top: 1.15rem; padding-bottom: 2.4rem; max-width: 1180px; }}
        div[data-testid="stMetric"] {{
            background: {COLORS['card']};
            border: 1px solid {COLORS['border']};
            box-shadow: 0 1px 2px rgba(16,24,40,.04);
            padding: 14px 16px;
            border-radius: 14px;
        }}
        .rba-title {{ font-size: 1.55rem; font-weight: 700; color: #0F172A; margin: 0 0 4px 0; }}
        .rba-subtitle {{ color: #64748B; font-size: 0.95rem; margin: 0 0 12px 0; }}
        .rba-demo-banner {{
            background: #FFF7ED; border: 1px solid #FED7AA; color: #9A3412;
            border-radius: 12px; padding: 10px 14px; margin-bottom: 12px; font-size: 0.92rem;
        }}
        .rba-local-banner {{
            background: #EFF6FF; border: 1px solid #BFDBFE; color: #1E3A8A;
            border-radius: 12px; padding: 10px 14px; margin-bottom: 12px; font-size: 0.92rem;
        }}
        .rba-chip {{
            display:inline-block; background:#ECFDF5; color:#065F46; border:1px solid #A7F3D0;
            border-radius:999px; padding:4px 10px; font-size:0.8rem; margin: 0 6px 8px 0;
        }}
        .rba-empty {{
            background: {COLORS['card']}; border: 1px dashed {COLORS['border']}; border-radius: 14px;
            padding: 28px 20px; text-align: center; color: #64748B; margin: 12px 0 18px 0;
        }}
        .rba-kpi-help {{ color:#64748B; font-size:0.78rem; margin-top:4px; min-height: 2.4em; }}
        .rba-tag {{
            display:inline-block; border-radius:999px; padding:2px 8px; font-size:0.75rem;
            border:1px solid transparent; margin-right:4px;
        }}
        .rba-tag-error {{ background:#FEF2F2; color:#B91C1C; border-color:#FECACA; }}
        .rba-tag-warning {{ background:#FFFBEB; color:#B45309; border-color:#FDE68A; }}
        .rba-tag-info {{ background:#EFF6FF; color:#1D4ED8; border-color:#BFDBFE; }}
        .rba-tag-success {{ background:#ECFDF5; color:#047857; border-color:#A7F3D0; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def mode_banner() -> None:
    if is_demo_mode():
        st.markdown(
            """
            <div class="rba-demo-banner">
              <strong>当前为脱敏演示数据</strong>：金额及门店名称为模拟数据，不代表真实经营结果。
              数据结构参考实际经营报表，仅用于功能演示与作品集展示。
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            """
            <div class="rba-local-banner">
              <strong>当前为本地真实数据模式</strong>：数据仅保存在本机 processed/local 目录。
              请手动选择文件导入；系统不会自动读取 data/source_copy。请勿将真实库上传 GitHub。
            </div>
            """,
            unsafe_allow_html=True,
        )


def page_header(title: str, subtitle: str) -> None:
    inject_css()
    mode_banner()
    st.markdown(f'<div class="rba-title">{title}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="rba-subtitle">{subtitle}</div>', unsafe_allow_html=True)


def style_fig(fig):
    fig.update_layout(**PLOTLY_LAYOUT)
    fig.update_xaxes(showgrid=False, linecolor=COLORS["border"])
    fig.update_yaxes(showgrid=True, gridcolor="#EEF2F7", zeroline=False)
    return fig


def kpi_card(column, label: str, value: str, help_key: Optional[str] = None, help_text: Optional[str] = None):
    with column:
        st.metric(label, value)
        text = help_text or (KPI_HELP.get(help_key, "") if help_key else "")
        if text:
            st.markdown(f'<div class="rba-kpi-help">{text}</div>', unsafe_allow_html=True)


def empty_state(message: str, hint: str = "") -> None:
    extra = f"<div style='margin-top:6px;font-size:0.85rem'>{hint}</div>" if hint else ""
    st.markdown(
        f"<div class='rba-empty'><strong>{message}</strong>{extra}</div>",
        unsafe_allow_html=True,
    )


def status_tag(severity: str) -> str:
    cls = {
        "error": "rba-tag-error",
        "warning": "rba-tag-warning",
        "info": "rba-tag-info",
        "success": "rba-tag-success",
    }.get(severity, "rba-tag-info")
    return f"<span class='rba-tag {cls}'>{severity}</span>"


def meta_strip(
    coverage_start: Optional[str],
    coverage_end: Optional[str],
    updated_at: Optional[str],
    source_label: Optional[str] = None,
) -> None:
    src = source_label or mode_label()
    st.markdown(
        f"""
        <span class="rba-chip">数据来源：{src}</span>
        <span class="rba-chip">覆盖 {coverage_start or '-'} ~ {coverage_end or '-'}</span>
        <span class="rba-chip">更新 {updated_at or '-'}</span>
        """,
        unsafe_allow_html=True,
    )


def render_filter_bar(stores: list[dict], key_prefix: str = "f"):
    labels = {
        f"{s['brand_name']}·{s['store_name']}（{s.get('business_type') or '-'}）": s["store_id"]
        for s in stores
    }
    c1, c2, c3 = st.columns([2.2, 1, 1])
    selected = c1.multiselect(
        "门店筛选",
        options=list(labels.keys()),
        default=list(labels.keys()),
        key=f"{key_prefix}_stores",
    )
    start = c2.date_input("开始日期", value=None, key=f"{key_prefix}_start")
    end = c3.date_input("结束日期", value=None, key=f"{key_prefix}_end")
    store_ids = [labels[x] for x in selected] if selected else []
    start_s = start.isoformat() if isinstance(start, date) else None
    end_s = end.isoformat() if isinstance(end, date) else None
    return store_ids, start_s, end_s


def rename_columns(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return df
    mapping = {c: COLUMN_LABELS.get(c, c) for c in df.columns}
    return df.rename(columns=mapping)


def searchable_table(df: pd.DataFrame, key: str, height: int = 360) -> pd.DataFrame:
    if df is None or df.empty:
        empty_state("暂无明细数据")
        return df
    view = rename_columns(df.copy())
    q = st.text_input("搜索明细（匹配任意列文本）", key=f"{key}_search")
    if q:
        mask = view.astype(str).apply(lambda col: col.str.contains(q, case=False, na=False)).any(axis=1)
        view = view[mask]
    st.dataframe(view, use_container_width=True, hide_index=True, height=height)
    return view


def export_csv_button(df: pd.DataFrame, filename_prefix: str, key: str) -> None:
    from restaurant_analytics.config import export_dir

    if df is None or df.empty:
        st.caption("无数据可导出")
        return
    if st.button("导出当前结果为 CSV", key=key):
        out = export_dir()
        stamp = pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
        path = out / f"{filename_prefix}_{stamp}.csv"
        rename_columns(df).to_csv(path, index=False, encoding="utf-8-sig")
        st.success(f"已导出：{path}")


# backward-compatible alias
def demo_banner() -> None:
    mode_banner()


def meta_chips(coverage_start, coverage_end, updated_at):
    meta_strip(coverage_start, coverage_end, updated_at)
