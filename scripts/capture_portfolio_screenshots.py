# -*- coding: utf-8 -*-
"""Capture real Streamlit screenshots into the desktop portfolio pack."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def portfolio_shot_dir() -> Path:
    try:
        import ctypes
        from ctypes import wintypes

        buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
        ctypes.windll.shell32.SHGetFolderPathW(None, 0, None, 0, buf)
        desk = Path(buf.value)
    except Exception:
        desk = Path(os.environ["USERPROFILE"]) / "Desktop"
    out = desk / "多门店餐饮经营数据分析系统_产品作品集" / "02_系统界面截图"
    out.mkdir(parents=True, exist_ok=True)
    return out


PAGES = [
    ("", "01_经营总览.png"),
    ("store-analysis", "02_门店分析.png"),
    ("income-analysis", "03_收入分析.png"),
    ("expense-analysis", "04_支出分析.png"),
    ("data-adapter", "05_数据适配中心.png"),
    ("data-import", "06_数据导入.png"),
    ("data-quality", "07_数据质量.png"),
    ("import-history", "08_导入历史.png"),
    ("data-sources", "09_数据来源管理.png"),
]


def main() -> None:
    base = os.environ.get("RBA_SHOT_BASE", "http://127.0.0.1:8501")
    out_dir = portfolio_shot_dir()
    print("out:", out_dir)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1.25)
        page = context.new_page()
        for path, name in PAGES:
            url = base.rstrip("/") + ("/" + path if path else "/")
            print("capture", url, "->", name)
            page.goto(url, wait_until="networkidle", timeout=60000)
            # Streamlit hydrates after first paint
            page.wait_for_timeout(2500)
            try:
                page.wait_for_selector("section[data-testid='stSidebar']", timeout=20000)
            except Exception:
                pass
            page.wait_for_timeout(1500)
            dest = out_dir / name
            page.screenshot(path=str(dest), full_page=False)
            print(" saved", dest, dest.stat().st_size)
        browser.close()
    print("done")


if __name__ == "__main__":
    main()
