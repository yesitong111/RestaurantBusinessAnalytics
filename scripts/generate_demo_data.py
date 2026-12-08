# -*- coding: utf-8 -*-
"""Generate desensitized demo Excel ledgers. Never writes to data/source_copy/."""

from __future__ import annotations

from pathlib import Path
from datetime import date, timedelta
import random

from openpyxl import Workbook
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "demo"
OUT.mkdir(parents=True, exist_ok=True)

RNG = random.Random(42)

EXPENSE_L1 = ["自行采购", "公司采购", "人员支出", "运营支出"]
EXPENSE_L2 = {
    "自行采购": ["生鲜采购", "调料", "包装耗材", "临时买菜"],
    "公司采购": ["集中订货", "总部配送"],
    "人员支出": ["小时工", "兼职补贴"],
    "运营支出": ["电费", "水费", "店铺租金", "推广费", "平台服务费"],
}


def add_expense_sheet(wb: Workbook, start: date, days: int) -> None:
    ws = wb.create_sheet("支出", 0)
    ws["D1"] = f"=SUBTOTAL(9,D3:D200)"
    ws["A2"] = "日期"
    ws["B2"] = "一级目录"
    ws["C2"] = "二级目录"
    ws["D2"] = "金额"
    ws["E2"] = "备注"

    dv = DataValidation(
        type="list",
        formula1='"自行采购,公司采购,人员支出,运营支出"',
        allow_blank=False,
    )
    ws.add_data_validation(dv)
    dv.add("B3:B200")

    row = 3
    for offset in range(days):
        d = start + timedelta(days=offset)
        n_lines = RNG.randint(1, 4)
        for i in range(n_lines):
            l1 = RNG.choice(EXPENSE_L1)
            l2 = RNG.choice(EXPENSE_L2[l1])
            amount = round(RNG.uniform(30, 1800), 2)
            ws.cell(row, 1, d if i == 0 else None)
            ws.cell(row, 2, l1)
            ws.cell(row, 3, l2)
            ws.cell(row, 4, amount)
            row += 1


def add_income_fruit(wb: Workbook, start: date, days: int) -> None:
    ws = wb.create_sheet("收入", 1)
    headers = ["日期", "星期", "美团", "淘宝", "京东", "其他", "金额", "备注", None, "日期", "类型", "金额", "备注"]
    for c, h in enumerate(headers, 1):
        if h:
            ws.cell(2, c, h)
    ws["J1"] = "回款"
    ws["G1"] = f"=SUM(G3:G{2+days})"
    ws["L1"] = f"=SUM(L3:L{2+days})"

    weekdays = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
    for i in range(days):
        r = 3 + i
        d = start + timedelta(days=i)
        mt = round(RNG.uniform(40, 260), 2)
        tb = round(RNG.uniform(80, 320), 2)
        jd = round(RNG.uniform(20, 220), 2)
        other = round(RNG.uniform(0, 60), 2) if RNG.random() > 0.7 else None
        ws.cell(r, 1, d)
        ws.cell(r, 2, weekdays[d.weekday()])
        ws.cell(r, 3, mt)
        ws.cell(r, 4, tb)
        ws.cell(r, 5, jd)
        if other is not None:
            ws.cell(r, 6, other)
        ws.cell(r, 7, f"=SUM(C{r}:F{r})")

    # one remittance sample
    ws.cell(3, 10, start + timedelta(days=14))
    ws.cell(3, 11, "平台结算")
    ws.cell(3, 12, round(RNG.uniform(3000, 8000), 2))


def add_income_simple(wb: Workbook, start: date, days: int) -> None:
    ws = wb.create_sheet("收入", 1)
    for c, h in enumerate(["日期", "星期", "金额", "备注"], 1):
        ws.cell(2, c, h)
    ws["F1"] = "公司回款"
    for c, h in enumerate(["日期", "星期", "金额", "备注"], 6):
        ws.cell(2, c, h)
    ws["C1"] = f"=SUM(C3:C{2+days})"
    ws["H1"] = "=SUM(H3:H12)"

    weekdays = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
    for i in range(days):
        r = 3 + i
        d = start + timedelta(days=i)
        ws.cell(r, 1, d)
        ws.cell(r, 2, weekdays[d.weekday()])
        ws.cell(r, 3, round(RNG.uniform(1800, 4200), 2))

    ws.cell(3, 6, start + timedelta(days=10))
    ws.cell(3, 8, round(RNG.uniform(8000, 20000), 2))
    ws.cell(4, 8, round(RNG.uniform(5000, 15000), 2))


def add_income_sqb(wb: Workbook, start: date, days: int) -> None:
    ws = wb.create_sheet("收入", 1)
    for c, h in enumerate(["日期", "星期", "金额", "收钱吧", "备注"], 1):
        ws.cell(2, c, h)
    ws["G1"] = "公司回款"
    for c, h in enumerate(["日期", "星期", "金额", "备注"], 7):
        ws.cell(2, c, h)
    ws["C1"] = f"=SUM(C3:C{2+days},D3:D{2+days})"
    ws["I1"] = "=SUM(I3:I6)"
    ws["G8"] = "收钱吧回馈"
    ws["I8"] = "=SUM(I10:I13)"
    for c, h in enumerate(["日期", "星期", "金额", "备注"], 7):
        ws.cell(9, c, h)

    weekdays = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
    for i in range(days):
        r = 3 + i
        d = start + timedelta(days=i)
        ws.cell(r, 1, d)
        ws.cell(r, 2, weekdays[d.weekday()])
        ws.cell(r, 3, round(RNG.uniform(1500, 5000), 2))
        if RNG.random() > 0.75:
            ws.cell(r, 4, round(RNG.uniform(50, 400), 2))

    ws.cell(3, 7, start + timedelta(days=12))
    ws.cell(3, 9, round(RNG.uniform(10000, 25000), 2))
    ws.cell(4, 9, round(RNG.uniform(8000, 18000), 2))


def add_summary_sheet(wb: Workbook, income_variant: str) -> None:
    ws = wb.create_sheet("汇总", 2)
    ws.merge_cells("A1:H1")
    ws["A1"] = "汇总表"
    ws["A2"] = "月份"
    ws["B2"] = "支出"
    ws["F2"] = "收入"
    ws["H2"] = "结余"
    ws["A3"] = None
    ws["B3"] = "公司采购"
    ws["C3"] = "运营支出"
    ws["D3"] = "自行采购"
    ws["E3"] = "人员支出"
    ws["F3"] = "登记收入"
    ws["G3"] = "公司回款"
    ws["H3"] = "当月"
    ws["I3"] = "累计"
    ws["A4"] = "当月"
    ws["B4"] = '=SUMIFS(支出!D:D,支出!B:B,B3)'
    ws["C4"] = '=SUMIFS(支出!D:D,支出!B:B,C3)'
    ws["D4"] = '=SUMIFS(支出!D:D,支出!B:B,D3)'
    ws["E4"] = '=SUMIFS(支出!D:D,支出!B:B,E3)'
    if income_variant == "fruit":
        ws["F4"] = "=收入!G1"
        ws["G4"] = "=收入!L1"
    elif income_variant == "simple":
        ws["F4"] = "=收入!C1"
        ws["G4"] = "=收入!H1"
    else:
        ws["F4"] = "=收入!C1"
        ws["G4"] = "=收入!I1"
    # working-assumption balance for demo readability
    ws["H4"] = "=F4-(B4+C4+D4+E4)"
    ws["I4"] = "=H4"


def build_file(filename: str, start: date, days: int, income_variant: str) -> Path:
    wb = Workbook()
    # remove default
    default = wb.active
    wb.remove(default)
    add_expense_sheet(wb, start, days)
    if income_variant == "fruit":
        add_income_fruit(wb, start, days)
    elif income_variant == "simple":
        add_income_simple(wb, start, days)
    else:
        add_income_sqb(wb, start, days)
    add_summary_sheet(wb, income_variant)
    path = OUT / filename
    wb.save(path)
    return path


def main() -> None:
    files = [
        ("demo_fruit_east_2026_11.xlsx", date(2026, 11, 1), 30, "fruit"),
        ("demo_noodle_plaza_2026_10.xlsx", date(2026, 10, 1), 31, "simple"),
        ("demo_noodle_plaza_2026_11.xlsx", date(2026, 11, 1), 30, "simple"),
        ("demo_noodle_east_2026_11.xlsx", date(2026, 11, 1), 30, "sqb"),
        ("demo_noodle_golden_2026_10.xlsx", date(2026, 10, 1), 31, "sqb"),
        ("demo_noodle_golden_2026_11.xlsx", date(2026, 11, 1), 30, "sqb"),
    ]
    for name, start, days, variant in files:
        path = build_file(name, start, days, variant)
        print("wrote", path.name)

    readme = OUT / "README.md"
    readme.write_text(
        """# Demo data (desensitized)

These workbooks are **synthetic** and safe for demos / portfolio screenshots.

- Same sheet layout as real ledgers: `支出` / `收入` / `汇总`
- Fictional store names and perturbed amounts
- Do **not** confuse with `data/source_copy/` real family data

Generated by `scripts/generate_demo_data.py`.
""",
        encoding="utf-8",
    )
    print("done")


if __name__ == "__main__":
    main()
