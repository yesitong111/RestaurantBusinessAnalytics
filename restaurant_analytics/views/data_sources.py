# -*- coding: utf-8 -*-
from __future__ import annotations

import pandas as pd
import streamlit as st

from restaurant_analytics.database.db_manager import fetch_all, init_db
from restaurant_analytics.ui_utils import empty_state, page_header, rename_columns, section_title


STATUS_LABEL = {
    "connected": "已接入",
    "pending_export": "待获取导出文件",
    "not_connected": "未接入",
}


def render() -> None:
    page_header(
        "数据来源管理",
        "登记当前已有与尚未接入的数据来源。不伪造平台接口状态；优先支持合法导出的 Excel/CSV。",
    )
    init_db()

    catalog = fetch_all(
        "SELECT source_key, source_name, category, status, import_method, notes, updated_at FROM data_source_catalog ORDER BY source_key"
    )
    if not catalog:
        empty_state("来源目录为空", "请重新初始化数据库。")
        return

    section_title("来源总览")
    df = pd.DataFrame([dict(r) for r in catalog])
    df["status_label"] = df["status"].map(STATUS_LABEL).fillna(df["status"])
    st.dataframe(
        df.rename(
            columns={
                "source_name": "来源名称",
                "category": "类别",
                "status_label": "状态",
                "import_method": "导入方式",
                "notes": "说明",
                "updated_at": "更新时间",
            }
        )[["来源名称", "类别", "状态", "导入方式", "说明", "更新时间"]],
        use_container_width=True,
        hide_index=True,
    )

    st.warning(
        "美团 / 闪购 / 点桌码：当前不能自动获取。"
        "未来仅支持用户合法取得的导出文件或官方授权 API；"
        "禁止未授权抓取、模拟登录或绕过平台限制。"
        "订单金额、商家实收、平台优惠、退款、服务费、结算金额必须分列识别，不得统称营业额。"
    )

    section_title("已导入 Excel 覆盖情况")
    batches = fetch_all(
        """
        SELECT
          CASE WHEN IFNULL(s.store_name,'') = '' THEN s.brand_name ELSE (s.brand_name || '·' || s.store_name) END AS store_label,
          b.source_filename,
          b.period_label,
          b.coverage_start,
          b.coverage_end,
          b.imported_at,
          b.parser_version,
          b.import_strategy,
          b.status
        FROM import_batches b
        LEFT JOIN stores s ON s.store_id = b.store_id
        WHERE b.status = 'imported'
        ORDER BY b.imported_at DESC
        """
    )
    if not batches:
        empty_state("尚无已导入批次", "演示模式请用 run_demo.bat；本地模式请手动导入。")
    else:
        st.dataframe(rename_columns(pd.DataFrame([dict(r) for r in batches])), use_container_width=True, hide_index=True)

    section_title("尚缺数据类型")
    st.markdown(
        """
        - 平台侧：订单金额 / 商家实收 / 平台优惠 / 退款 / 平台服务费 / 实际结算金额  
        - 堂食系统明细（点桌码等）  
        - 库存、配方、损耗（故不做真实毛利）  
        - 订单量（故不做客单价）  
        """
    )
