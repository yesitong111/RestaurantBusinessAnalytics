# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path
from typing import Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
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
    font=dict(family="IBM Plex Sans, Noto Sans SC, Segoe UI, sans-serif", color="#0F172A", size=12),
    margin=dict(l=48, r=20, t=36, b=48),
    hoverlabel=dict(bgcolor="white", font_size=12, font_family="IBM Plex Sans, Noto Sans SC"),
    colorway=["#0F766E", "#2563EB", "#D97706", "#7C3AED", "#0891B2", "#DC2626"],
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
)

COLORS = {
    "primary": "#0F766E",
    "secondary": "#2563EB",
    "accent": "#D97706",
    "muted": "#64748B",
    "danger": "#DC2626",
    "success": "#059669",
    "card": "#FFFFFF",
    "bg": "#F3F5F8",
    "border": "#E2E8F0",
    "soft": "#ECFDF5",
}


def inject_css() -> None:
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=Noto+Sans+SC:wght@400;500;700&display=swap');

        html, body, [class*="css"] {{
          font-family: 'IBM Plex Sans', 'Noto Sans SC', 'Segoe UI', sans-serif;
        }}
        .stApp {{ background: linear-gradient(180deg, #EEF2F6 0%, {COLORS['bg']} 220px, {COLORS['bg']} 100%); }}

        /* Hide Streamlit chrome that crowds the header */
        #MainMenu {{ visibility: hidden; }}
        header[data-testid="stHeader"] {{ background: transparent; }}
        div[data-testid="stToolbar"] {{ display: none !important; }}
        .stDeployButton, [data-testid="stDeployButton"] {{ display: none !important; }}
        div[data-testid="stDecoration"] {{ display: none !important; }}
        footer {{ visibility: hidden; }}

        section[data-testid="stSidebar"] {{
          background: {COLORS['card']};
          border-right: 1px solid {COLORS['border']};
        }}
        section[data-testid="stSidebar"] .stCaption {{
          color: {COLORS['muted']} !important;
        }}
        .block-container {{
          padding-top: 1.6rem;
          padding-bottom: 2.8rem;
          max-width: 1200px;
        }}

        div[data-testid="stMetric"] {{
          background: {COLORS['card']};
          border: 1px solid {COLORS['border']};
          box-shadow: 0 1px 2px rgba(15,23,42,.04);
          padding: 16px 18px 12px 18px;
          border-radius: 16px;
        }}
        div[data-testid="stMetric"] label {{
          color: {COLORS['muted']} !important;
          font-weight: 500 !important;
        }}
        div[data-testid="stMetric"] [data-testid="stMetricValue"] {{
          font-size: 1.55rem !important;
          font-weight: 700 !important;
          color: #0F172A !important;
        }}

        div[data-testid="stExpander"] {{
          background: {COLORS['card']};
          border: 1px solid {COLORS['border']};
          border-radius: 14px;
        }}

        .rba-title {{
          font-size: 1.65rem;
          font-weight: 700;
          color: #0F172A;
          margin: 0 0 6px 0;
          letter-spacing: -0.02em;
          line-height: 1.25;
        }}
        .rba-subtitle {{
          color: {COLORS['muted']};
          font-size: 0.95rem;
          margin: 0 0 14px 0;
          line-height: 1.5;
          max-width: 52rem;
        }}
        .rba-banner {{
          border-radius: 14px;
          padding: 12px 16px;
          margin: 0 0 16px 0;
          font-size: 0.9rem;
          line-height: 1.55;
          max-width: 100%;
          box-sizing: border-box;
        }}
        .rba-demo-banner {{
          background: #FFF7ED;
          border: 1px solid #FDBA74;
          color: #9A3412;
        }}
        .rba-local-banner {{
          background: #EFF6FF;
          border: 1px solid #93C5FD;
          color: #1E3A8A;
        }}
        .rba-chip {{
          display: inline-block;
          background: {COLORS['soft']};
          color: #065F46;
          border: 1px solid #A7F3D0;
          border-radius: 999px;
          padding: 5px 11px;
          font-size: 0.8rem;
          margin: 0 8px 10px 0;
          white-space: nowrap;
        }}
        .rba-chip-muted {{
          background: #F8FAFC;
          color: #475569;
          border-color: #E2E8F0;
        }}
        .rba-empty {{
          background: {COLORS['card']};
          border: 1px dashed {COLORS['border']};
          border-radius: 16px;
          padding: 36px 24px;
          text-align: center;
          color: {COLORS['muted']};
          margin: 14px 0 18px 0;
        }}
        .rba-empty strong {{ color: #0F172A; font-size: 1.05rem; }}
        .rba-kpi-help {{
          color: {COLORS['muted']};
          font-size: 0.78rem;
          margin-top: 6px;
          min-height: 2.6em;
          line-height: 1.45;
        }}
        .rba-tag {{
          display: inline-block;
          border-radius: 999px;
          padding: 2px 8px;
          font-size: 0.75rem;
          border: 1px solid transparent;
          margin-right: 4px;
        }}
        .rba-tag-error {{ background:#FEF2F2; color:#B91C1C; border-color:#FECACA; }}
        .rba-tag-warning {{ background:#FFFBEB; color:#B45309; border-color:#FDE68A; }}
        .rba-tag-info {{ background:#EFF6FF; color:#1D4ED8; border-color:#BFDBFE; }}
        .rba-tag-assumption {{ background:#F5F3FF; color:#6D28D9; border-color:#DDD6FE; }}
        .rba-tag-success {{ background:#ECFDF5; color:#047857; border-color:#A7F3D0; }}
        .rba-section {{
          margin: 8px 0 4px 0;
          font-size: 1.05rem;
          font-weight: 600;
          color: #0F172A;
        }}
        .rba-panel {{
          background: {COLORS['card']};
          border: 1px solid {COLORS['border']};
          border-radius: 16px;
          padding: 14px 16px 8px 16px;
          margin-bottom: 12px;
          box-shadow: 0 1px 2px rgba(15,23,42,.03);
        }}
        .rba-guide {{
          background: {COLORS['card']};
          border: 1px solid {COLORS['border']};
          border-radius: 16px;
          padding: 16px 18px;
          margin: 8px 0 16px 0;
          color: #334155;
          line-height: 1.6;
        }}
        .rba-guide ol {{ margin: 8px 0 0 1.1rem; padding: 0; }}
        .rba-guide code {{
          background: #F1F5F9;
          padding: 1px 6px;
          border-radius: 6px;
          font-size: 0.85em;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def mode_banner() -> None:
    if is_demo_mode():
        st.markdown(
            """
            <div class="rba-banner rba-demo-banner">
              <strong>合成演示数据</strong>：基于真实 Excel 结构构造；门店名称及金额均为模拟数据，
              不代表真实经营结果。仅用于功能演示与作品集展示。
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            """
            <div class="rba-banner rba-local-banner">
              <strong>当前为本地真实数据模式</strong>：数据只保存在本机
              <code>data/processed/local</code>。请手动导入 Excel；不会自动读取
              <code>data/source_copy</code>。请勿把真实库上传到公开仓库。
            </div>
            """,
            unsafe_allow_html=True,
        )


def page_header(title: str, subtitle: str) -> None:
    inject_css()
    mode_banner()
    st.markdown(f'<div class="rba-title">{title}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="rba-subtitle">{subtitle}</div>', unsafe_allow_html=True)


def section_title(text: str) -> None:
    st.markdown(f'<div class="rba-section">{text}</div>', unsafe_allow_html=True)


def style_fig(fig):
    fig.update_layout(**PLOTLY_LAYOUT)
    fig.update_xaxes(showgrid=False, linecolor=COLORS["border"], ticks="outside", tickcolor=COLORS["border"])
    fig.update_yaxes(showgrid=True, gridcolor="#E8EEF5", zeroline=False, ticks="outside")
    return fig


def chart_income_trend(df: pd.DataFrame, date_col: str = "biz_date", value_col: str = "amount_registered"):
    """Area + line trend for registered income."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df[date_col],
            y=df[value_col],
            mode="lines",
            line=dict(color=COLORS["primary"], width=2.5),
            fill="tozeroy",
            fillcolor="rgba(15,118,110,0.12)",
            name="登记收入",
            hovertemplate="%{x}<br>登记收入：¥%{y:,.2f}<extra></extra>",
        )
    )
    return style_fig(fig)


def chart_hbar(df: pd.DataFrame, label_col: str, value_col: str, value_title: str):
    ordered = df.sort_values(value_col, ascending=True)
    fig = px.bar(
        ordered,
        x=value_col,
        y=label_col,
        orientation="h",
        labels={value_col: value_title, label_col: ""},
        text_auto=".2s",
    )
    fig.update_traces(marker_color=COLORS["primary"], textposition="outside", cliponaxis=False)
    fig.update_layout(margin=dict(l=16, r=48, t=24, b=24))
    return style_fig(fig)


def chart_donut(df: pd.DataFrame, names: str, values: str):
    fig = px.pie(
        df,
        names=names,
        values=values,
        hole=0.58,
    )
    fig.update_traces(
        textposition="outside",
        textinfo="label+percent",
        pull=[0.02] * len(df),
    )
    fig.update_layout(showlegend=False, margin=dict(l=16, r=16, t=24, b=24))
    return style_fig(fig)


def chart_grouped_daily(income_daily: pd.DataFrame, expense_daily: pd.DataFrame):
    """Side-by-side daily comparison without dual axis."""
    fig = go.Figure()
    if income_daily is not None and not income_daily.empty:
        fig.add_trace(
            go.Bar(
                x=income_daily["biz_date"],
                y=income_daily["amount_registered"],
                name="登记收入",
                marker_color=COLORS["primary"],
                hovertemplate="%{x}<br>登记收入：¥%{y:,.2f}<extra></extra>",
            )
        )
    if expense_daily is not None and not expense_daily.empty:
        fig.add_trace(
            go.Bar(
                x=expense_daily["biz_date"],
                y=expense_daily["amount"],
                name="支出",
                marker_color=COLORS["accent"],
                hovertemplate="%{x}<br>支出：¥%{y:,.2f}<extra></extra>",
            )
        )
    fig.update_layout(barmode="group")
    return style_fig(fig)


def kpi_card(column, label: str, value: str, help_key: Optional[str] = None, help_text: Optional[str] = None):
    with column:
        st.metric(label, value)
        text = help_text or (KPI_HELP.get(help_key, "") if help_key else "")
        if text:
            st.markdown(f'<div class="rba-kpi-help">{text}</div>', unsafe_allow_html=True)


def empty_state(message: str, hint: str = "") -> None:
    extra = f"<div style='margin-top:8px;font-size:0.88rem;line-height:1.5'>{hint}</div>" if hint else ""
    st.markdown(
        f"<div class='rba-empty'><strong>{message}</strong>{extra}</div>",
        unsafe_allow_html=True,
    )


def import_guide_panel() -> None:
    sample_hint = (
        "可到「数据导入」选择 <code>练习样本（脱敏）</code>，导入 "
        "<code>data/samples</code> 里的模拟 Excel。"
        if not is_demo_mode()
        else "可点击上方「装载演示数据」，或到「数据导入」导入练习样本。"
    )
    st.markdown(
        f"""
        <div class="rba-guide">
          <strong>如何让看板跑起来</strong>
          <ol>
            <li>{sample_hint}</li>
            <li>导入时选择对应门店 → 预览 → 检查 → 勾选确认后写入。</li>
            <li>返回本页，设置日期范围后即可看到 KPI 与图表。</li>
          </ol>
        </div>
        """,
        unsafe_allow_html=True,
    )


def status_tag(severity: str) -> str:
    cls = {
        "error": "rba-tag-error",
        "warning": "rba-tag-warning",
        "info": "rba-tag-info",
        "assumption": "rba-tag-assumption",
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
        <span class="rba-chip rba-chip-muted">覆盖 {coverage_start or '-'} ~ {coverage_end or '-'}</span>
        <span class="rba-chip rba-chip-muted">更新 {updated_at or '-'}</span>
        """,
        unsafe_allow_html=True,
    )


def _default_coverage_dates():
    """Best-effort default range from imported income coverage."""
    try:
        from restaurant_analytics.database.db_manager import fetch_all

        rows = fetch_all(
            """
            SELECT MIN(coverage_start) AS s, MAX(coverage_end) AS e
            FROM import_batches WHERE status='imported'
            """
        )
        if rows and rows[0]["s"] and rows[0]["e"]:
            return date.fromisoformat(str(rows[0]["s"])), date.fromisoformat(str(rows[0]["e"]))
    except Exception:
        pass
    return None, None


def render_filter_bar(stores: list[dict], key_prefix: str = "f"):
    from restaurant_analytics.database.db_manager import format_store_label

    labels = {
        f"{format_store_label(s['brand_name'], s['store_name'])}（{s.get('business_type') or '-'}）": s["store_id"]
        for s in stores
    }
    d0, d1 = _default_coverage_dates()
    c1, c2, c3 = st.columns([2.4, 1, 1])
    selected = c1.multiselect(
        "门店筛选",
        options=list(labels.keys()),
        default=list(labels.keys()),
        key=f"{key_prefix}_stores",
    )
    start = c2.date_input("开始日期", value=d0, key=f"{key_prefix}_start", format="YYYY-MM-DD")
    end = c3.date_input("结束日期", value=d1, key=f"{key_prefix}_end", format="YYYY-MM-DD")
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
    provenance_explorer(df, key=f"{key}_prov")
    return view


def provenance_explorer(df: pd.DataFrame, key: str = "prov") -> None:
    """Allow inspecting source file / sheet / row for a selected fact row."""
    if df is None or df.empty:
        return
    if "batch_id" not in df.columns or "source_row" not in df.columns:
        st.caption("当前明细缺少 batch_id/source_row，来源追溯不完整（不编造）。")
        return
    with st.expander("查看来源（原始文件 / Sheet / 行号）", expanded=False):
        from restaurant_analytics.core.provenance_service import explain_fact_row

        options = []
        for i, row in df.head(200).iterrows():
            label = (
                f"batch={int(row['batch_id'])}｜row={row.get('source_row')}｜"
                f"{row.get('biz_date') or '-'}｜{row.get('category_l2') or row.get('amount_registered') or row.get('amount')}"
            )
            options.append((label, i))
        if not options:
            st.caption("无可选行")
            return
        labels = [o[0] for o in options]
        pick = st.selectbox("选择明细行", labels, key=f"{key}_pick")
        idx = options[labels.index(pick)][1]
        row = df.loc[idx]
        sheet = row.get("source_sheet")
        if pd.isna(sheet):
            sheet = None
        info = explain_fact_row(
            batch_id=int(row["batch_id"]),
            source_row=None if pd.isna(row.get("source_row")) else int(row["source_row"]),
            source_sheet=None if sheet is None else str(sheet),
        )
        if not info.get("complete"):
            st.warning(info.get("reason") or "来源不完整")
        st.json(info)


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


def demo_banner() -> None:
    mode_banner()


def meta_chips(coverage_start, coverage_end, updated_at):
    meta_strip(coverage_start, coverage_end, updated_at)
