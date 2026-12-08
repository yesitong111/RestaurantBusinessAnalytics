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
                    "info",
                    "date_forward_filled",
                    "日期由上一行填充（工作假设）",
                    row.get("biz_date"),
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


def _issue(sheet, source_row, field, severity, code, message, raw) -> dict[str, Any]:
    return {
        "sheet_name": sheet,
        "source_row": source_row,
        "field_name": field,
        "severity": severity,
        "issue_code": code,
        "message": message,
        "raw_value": None if raw is None else str(raw),
    }
