# -*- coding: utf-8 -*-
"""Deterministic cleaning that does not invent business meaning."""

from __future__ import annotations

from typing import Any


CATEGORY_ALIASES = {
    "快驴，": "快驴",
    "跨驴": "快驴",
    "快驴买菜": "快驴",
    "百果峰补交": "百果蜂补缴",
}


def normalize_text(value: str | None) -> str | None:
    if value is None:
        return None
    text = str(value).strip().replace("\u3000", " ")
    return text or None


def clean_expense_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cleaned = []
    for row in rows:
        item = dict(row)
        item["category_l1"] = normalize_text(item.get("category_l1"))
        l2 = normalize_text(item.get("category_l2"))
        if l2 in CATEGORY_ALIASES:
            l2 = CATEGORY_ALIASES[l2]
        item["category_l2"] = l2
        item["remark"] = normalize_text(item.get("remark"))
        cleaned.append(item)
    return cleaned


def clean_income_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cleaned = []
    for row in rows:
        item = dict(row)
        item["weekday"] = normalize_text(item.get("weekday"))
        item["remark"] = normalize_text(item.get("remark"))
        cleaned.append(item)
    return cleaned


def clean_remit_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cleaned = []
    for row in rows:
        item = dict(row)
        item["remittance_type"] = normalize_text(item.get("remittance_type"))
        item["remark"] = normalize_text(item.get("remark"))
        cleaned.append(item)
    return cleaned
