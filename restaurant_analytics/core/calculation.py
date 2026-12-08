# -*- coding: utf-8 -*-
"""
Calculation rules for V1.

Working assumptions are labeled explicitly. See:
docs/data_research/07_confirmed_answers_and_working_assumptions.md
"""

from __future__ import annotations

from typing import Any


CALC_RULES = [
    {
        "metric": "expense_total",
        "formula": "SUM(expense.amount)",
        "source_fields": ["expense_lines.amount"],
        "notes": "本批/筛选范围内支出合计",
    },
    {
        "metric": "registered_income_total",
        "formula": "SUM(income_daily.amount_registered)",
        "source_fields": ["income_daily.amount_registered"],
        "notes": "登记收入工作定义；fruit=渠道合计；sqb=金额+收钱吧",
    },
    {
        "metric": "remittance_total",
        "formula": "SUM(income_remittance.amount)",
        "source_fields": ["income_remittance.amount"],
        "notes": "公司回款/回款，与登记收入分开统计",
    },
    {
        "metric": "balance_working_assumption",
        "formula": "registered_income_total - expense_total",
        "source_fields": ["registered_income_total", "expense_total"],
        "notes": "工作假设结余，不是审计口径；非 Excel 下沙宝龙原公式",
    },
]


def summarize_batch_metrics(
    expense_rows: list[dict[str, Any]],
    income_rows: list[dict[str, Any]],
    remit_rows: list[dict[str, Any]],
) -> dict[str, float]:
    expense_total = sum(r["amount"] for r in expense_rows if r.get("amount") is not None)
    income_total = sum(
        r["amount_registered"] for r in income_rows if r.get("amount_registered") is not None
    )
    remit_total = sum(r["amount"] for r in remit_rows if r.get("amount") is not None)
    return {
        "expense_total": round(expense_total, 2),
        "registered_income_total": round(income_total, 2),
        "remittance_total": round(remit_total, 2),
        "balance_working_assumption": round(income_total - expense_total, 2),
    }
