# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import Any


VALID_L1 = {"自行采购", "公司采购", "人员支出", "运营支出"}


def validate_parsed(payload: dict[str, Any]) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []

    for row in payload.get("expense_rows", []):
        if row.get("amount") is None:
            raw = row.get("amount_raw")
            issues.append(
                _issue(
                    "支出",
                    row.get("source_row"),
                    "金额",
                    "error",
                    "amount_invalid",
                    "金额无法解析为数字",
                    raw,
                )
            )
        elif row["amount"] < 0:
            issues.append(
                _issue(
                    "支出",
                    row.get("source_row"),
                    "金额",
                    "warning",
                    "negative_amount",
                    "支出金额为负数，已标记待确认",
                    row["amount"],
                )
            )
        if not row.get("biz_date"):
            issues.append(
                _issue(
                    "支出",
                    row.get("source_row"),
                    "日期",
                    "warning",
                    "missing_date",
                    "缺少日期且无法向前填充",
                    None,
                )
            )
        elif row.get("date_filled"):
            issues.append(
                _issue(
                    "支出",
                    row.get("source_row"),
                    "日期",
                    "assumption",
                    "date_forward_filled",
                    "日期由上一行填充（已声明工作假设，非阻断错误）",
                    row.get("biz_date"),
                    suggestion="若业务上不允许空日期继承，请回源表补全后再导入。",
                    normalized_value=row.get("biz_date"),
                )
            )
        l1 = row.get("category_l1")
        if not l1:
            issues.append(
                _issue("支出", row.get("source_row"), "一级目录", "error", "missing_l1", "缺少一级目录", None)
            )
        elif l1 not in VALID_L1:
            issues.append(
                _issue(
                    "支出",
                    row.get("source_row"),
                    "一级目录",
                    "warning",
                    "unexpected_l1",
                    f"一级目录不在标准四类中: {l1}",
                    l1,
                )
            )

    for row in payload.get("income_rows", []):
        if row.get("amount_registered") is None and row.get("amount_main") is None:
            issues.append(
                _issue(
                    "收入",
                    row.get("source_row"),
                    "金额",
                    "warning",
                    "income_amount_missing",
                    "收入金额缺失或无法解析",
                    None,
                )
            )
        if not row.get("biz_date"):
            issues.append(
                _issue(
                    "收入",
                    row.get("source_row"),
                    "日期",
                    "warning",
                    "income_missing_date",
                    "收入行缺少日期",
                    None,
                )
            )

    if payload.get("income_template") == "unknown":
        issues.append(
            _issue("收入", None, "template", "error", "unknown_income_template", "无法识别收入表版式", None)
        )

    # duplicate expense signatures
    seen = set()
    for row in payload.get("expense_rows", []):
        key = (
            row.get("biz_date"),
            row.get("category_l1"),
            row.get("category_l2"),
            row.get("amount"),
        )
        if key in seen and key[0] is not None:
            issues.append(
                _issue(
                    "支出",
                    row.get("source_row"),
                    "整行",
                    "warning",
                    "possible_duplicate",
                    "可能重复的支出行",
                    str(key),
                )
            )
        seen.add(key)

    return issues


def _issue(
    sheet,
    source_row,
    field,
    severity,
    code,
    message,
    raw,
    suggestion: str | None = None,
    normalized_value=None,
) -> dict[str, Any]:
    default_suggestions = {
        "amount_invalid": "检查单元格是否为数字或可解析文本；公式需有缓存值。",
        "missing_l1": "补全一级目录，或在适配中心将该列映射后重导。",
        "missing_date": "补全日期，或确认是否允许前向填充假设。",
        "unknown_income_template": "在数据适配中心确认收入表字段映射，或选择正确 Sheet。",
        "negative_amount": "与业务确认是否为冲正；确认前勿当作正常支出。",
    }
    return {
        "sheet_name": sheet,
        "source_row": source_row,
        "field_name": field,
        "severity": severity,
        "issue_code": code,
        "message": message,
        "raw_value": None if raw is None else str(raw),
        "normalized_value": None if normalized_value is None else str(normalized_value),
        "suggestion": suggestion or default_suggestions.get(code, "请人工核对源表后决定是否导入。"),
        "resolution_status": "open",
    }


def summarize_issue_levels(issues: list[dict[str, Any]]) -> dict[str, int]:
    out = {"error": 0, "warning": 0, "info": 0, "assumption": 0}
    for i in issues:
        sev = i.get("severity") or "info"
        out[sev] = out.get(sev, 0) + 1
    return out


def has_blocking_errors(issues: list[dict[str, Any]]) -> bool:
    return any(i.get("severity") == "error" for i in issues)
