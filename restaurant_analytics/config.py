# -*- coding: utf-8 -*-
"""Runtime configuration: demo vs local data modes."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

MODE_DEMO = "demo"
MODE_LOCAL = "local"


def get_data_mode() -> str:
    mode = os.environ.get("RBA_DATA_MODE", MODE_DEMO).strip().lower()
    if mode not in {MODE_DEMO, MODE_LOCAL}:
        return MODE_DEMO
    return mode


def is_demo_mode() -> bool:
    return get_data_mode() == MODE_DEMO


def mode_root() -> Path:
    return ROOT / "data" / "processed" / get_data_mode()


def db_path() -> Path:
    return mode_root() / "analytics.db"


def upload_dir() -> Path:
    return mode_root() / "uploads"


def backup_dir() -> Path:
    return mode_root() / "backups"


def export_dir() -> Path:
    # exports stay under processed/mode to avoid mixing
    path = mode_root() / "exports"
    path.mkdir(parents=True, exist_ok=True)
    return path


def mode_label() -> str:
    return "演示模式（脱敏数据）" if is_demo_mode() else "本地真实数据模式"


COLUMN_LABELS = {
    "biz_date": "日期",
    "weekday": "星期",
    "store_label": "门店",
    "brand_name": "品牌",
    "store_name": "店名",
    "business_type": "业态",
    "store_code": "门店代码",
    "category_l1": "一级目录",
    "category_l2": "二级目录",
    "amount": "金额",
    "amount_main": "金额(主)",
    "amount_sqb": "收钱吧",
    "amount_registered": "登记收入",
    "channel_meituan": "美团",
    "channel_taobao": "淘宝",
    "channel_jd": "京东",
    "channel_other": "其他",
    "template_type": "收入模板",
    "remark": "备注",
    "date_filled": "日期已填充",
    "remittance_type": "回款类型",
    "source_filename": "文件名",
    "period_label": "期间",
    "coverage_start": "覆盖开始",
    "coverage_end": "覆盖结束",
    "row_count": "行数",
    "issue_count": "异常数",
    "status": "状态",
    "imported_at": "导入时间",
    "batch_id": "批次ID",
    "file_sha256": "文件指纹",
    "severity": "级别",
    "issue_code": "问题代码",
    "message": "说明",
    "sheet_name": "工作表",
    "source_row": "源行号",
    "field_name": "字段",
    "raw_value": "原始值",
}


KPI_HELP = {
    "registered_income": "登记收入：台账日报金额合计（按收入模板工作假设计算）。不等于公司回款，跨模板比较需谨慎。",
    "remittance": "公司回款：台账右侧回款区金额合计，与登记收入分列统计，不自动合并。",
    "expense_total": "支出合计：支出明细金额之和。采购金额≠食材消耗成本。",
    "store_count": "数据覆盖门店数：当前筛选下存在有效导入明细的门店数量（仅 imported 批次）。",
}
