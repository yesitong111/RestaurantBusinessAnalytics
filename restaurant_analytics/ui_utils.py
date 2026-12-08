# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def inject_css() -> None:
    st.markdown(
        """
        <style>
        .block-container {padding-top: 1.4rem; padding-bottom: 2rem; max-width: 1200px;}
        div[data-testid="stMetric"] {
            background: #f7f8fa;
            border: 1px solid #e6e8eb;
            padding: 12px 14px;
            border-radius: 10px;
        }
        .rba-muted {color:#667085; font-size: 0.92rem;}
        .rba-banner {
            background: linear-gradient(120deg, #0f3d3e 0%, #1f6f6a 55%, #2f9e8b 100%);
            color: white; padding: 18px 20px; border-radius: 14px; margin-bottom: 1rem;
        }
        .rba-banner h1 {color:white; font-size:1.45rem; margin:0 0 6px 0;}
        .rba-banner p {margin:0; opacity:0.92;}
        </style>
        """,
        unsafe_allow_html=True,
    )


def page_header(title: str, subtitle: str) -> None:
    inject_css()
    st.markdown(
        f"""
        <div class="rba-banner">
          <h1>{title}</h1>
          <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
