# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Inter, Segoe UI, Microsoft YaHei, sans-serif", color="#1f2937", size=12),
    margin=dict(l=24, r=16, t=48, b=24),
    hoverlabel=dict(bgcolor="white", font_size=12),
)

COLORS = {
    "primary": "#0F766E",
    "secondary": "#2563EB",
    "accent": "#D97706",
    "muted": "#64748B",
    "danger": "#DC2626",
    "card": "#FFFFFF",
    "bg": "#F5F7FA",
}


def inject_css() -> None:
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Noto+Sans+SC:wght@400;500;700&display=swap');

        html, body, [class*="css"]  {{
            font-family: 'DM Sans', 'Noto Sans SC', 'Segoe UI', sans-serif;
        }}
        .stApp {{
            background: linear-gradient(180deg, #F7F9FC 0%, #EEF2F7 100%);
        }}
        section[data-testid="stSidebar"] {{
            background: #FFFFFF;
            border-right: 1px solid #E5E7EB;
        }}
        section[data-testid="stSidebar"] * {{
            color: #111827 !important;
        }}
        .block-container {{
            padding-top: 1.2rem;
            padding-bottom: 2.5rem;
            max-width: 1180px;
        }}
        div[data-testid="stMetric"] {{
            background: {COLORS['card']};
            border: 1px solid #E5E7EB;
            box-shadow: 0 1px 2px rgba(16,24,40,.04);
            padding: 14px 16px;
            border-radius: 14px;
        }}
        div[data-testid="stMetric"] label {{
            color: #667085 !important;
        }}
        .rba-card {{
            background: {COLORS['card']};
            border: 1px solid #E5E7EB;
            border-radius: 14px;
            padding: 16px 18px;
            box-shadow: 0 1px 2px rgba(16,24,40,.04);
            margin-bottom: 12px;
        }}
        .rba-title {{
            font-size: 1.55rem;
            font-weight: 700;
            color: #0F172A;
            margin: 0 0 4px 0;
        }}
        .rba-subtitle {{
            color: #64748B;
            font-size: 0.95rem;
            margin: 0 0 14px 0;
        }}
        .rba-demo-banner {{
            background: #FFF7ED;
            border: 1px solid #FED7AA;
            color: #9A3412;
            border-radius: 12px;
            padding: 10px 14px;
            margin-bottom: 14px;
            font-size: 0.92rem;
        }}
        .rba-chip {{
            display:inline-block;
            background:#ECFDF5;
            color:#065F46;
            border:1px solid #A7F3D0;
            border-radius:999px;
            padding:4px 10px;
            font-size:0.8rem;
            margin-right:6px;
        }}
        .rba-section-label {{
            font-size: 0.78rem;
            letter-spacing: .04em;
            text-transform: uppercase;
            color: #94A3B8;
            margin-bottom: 6px;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def demo_banner() -> None:
    st.markdown(
        """
        <div class="rba-demo-banner">
          <strong>当前为脱敏演示数据</strong>：数据结构参考实际经营报表，金额及门店名称为模拟数据，不代表真实营业额。
        </div>
        """,
        unsafe_allow_html=True,
    )


def page_header(title: str, subtitle: str) -> None:
    inject_css()
    demo_banner()
    st.markdown(f'<div class="rba-title">{title}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="rba-subtitle">{subtitle}</div>', unsafe_allow_html=True)


def style_fig(fig):
    fig.update_layout(**PLOTLY_LAYOUT)
    fig.update_xaxes(showgrid=False, linecolor="#E5E7EB")
    fig.update_yaxes(showgrid=True, gridcolor="#EEF2F7", zeroline=False)
    return fig


def render_filter_bar(stores: list[dict], key_prefix: str = "f"):
    """Render common store + date filters. Returns store_ids, start, end."""
    from datetime import date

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


def meta_chips(coverage_start: Optional[str], coverage_end: Optional[str], updated_at: Optional[str]) -> None:
    st.markdown(
        f"""
        <span class="rba-chip">覆盖 {coverage_start or '-'} ~ {coverage_end or '-'}</span>
        <span class="rba-chip">更新 {updated_at or '-'}</span>
        """,
        unsafe_allow_html=True,
    )
