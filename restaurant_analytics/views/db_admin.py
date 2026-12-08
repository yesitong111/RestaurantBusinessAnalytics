# -*- coding: utf-8 -*-
from __future__ import annotations

from pathlib import Path

import streamlit as st

from restaurant_analytics.config import backup_dir, db_path, get_data_mode, mode_label
from restaurant_analytics.core.backup_service import create_backup, latest_backup, list_backups, restore_backup
from restaurant_analytics.database.db_manager import init_db
from restaurant_analytics.ui_utils import empty_state, page_header


def render() -> None:
    page_header("数据库备份与恢复", "按当前数据模式隔离操作 · 备份文件不入库 Git")
    init_db()

    st.write(
        {
            "当前模式": mode_label(),
            "模式代码": get_data_mode(),
            "数据库路径": str(db_path()),
            "备份目录": str(backup_dir()),
        }
    )

    latest = latest_backup()
    st.caption(f"最近备份：{latest.name if latest else '暂无'}")

    st.subheader("创建备份")
    note = st.text_input("备份备注（可选）", "")
    if st.button("手动创建 SQLite 备份", type="primary"):
        try:
            path = create_backup(note=note)
            st.success(f"备份成功：{path}")
            with path.open("rb") as f:
                st.download_button(
                    "下载该备份文件",
                    data=f.read(),
                    file_name=path.name,
                    mime="application/octet-stream",
                )
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

    st.subheader("已有备份")
    backups = list_backups()
    if not backups:
        empty_state("暂无备份文件")
        return

    names = {p.name: p for p in backups}
    pick = st.selectbox("选择备份", list(names.keys()))
    selected = names[pick]
    with selected.open("rb") as f:
        st.download_button(
            "下载所选备份",
            data=f.read(),
            file_name=selected.name,
            mime="application/octet-stream",
            key="dl_selected_backup",
        )

    st.subheader("从备份恢复")
    st.warning("恢复将覆盖当前模式数据库。恢复前会自动再做一次当前库安全备份。")
    confirm = st.checkbox("我确认恢复所选备份到当前模式数据库", value=False)
    if st.button("执行恢复", type="secondary", disabled=not confirm):
        try:
            path = restore_backup(selected)
            st.success(f"已恢复到：{path}")
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))
