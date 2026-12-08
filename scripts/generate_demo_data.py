# -*- coding: utf-8 -*-
"""Generate desensitized test ledgers for module showcase.

Amounts follow the *order of magnitude* observed in family catering ledgers
(research-only; real source_copy never modified). Names and values are fictional.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
import random
import shutil

from openpyxl import Workbook
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "data" / "demo"
TEST = ROOT / "data" / "test_ledgers"
SAMPLES = ROOT / "data" / "samples"

for d in (DEMO, TEST, SAMPLES):
    d.mkdir(parents=True, exist_ok=True)

WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]

# Desensitized category labels (structure mirrors real ledgers)
EXPENSE_L2 = {
    "自行采购": ["买菜平台", "调料干货", "包装耗材", "临时买菜", "鲜果配送", "干果辅料"],
    "公司采购": ["集中订货", "总部配送"],
    "人员支出": ["小时工", "兼职补贴"],
    "运营支出": ["电费", "水费", "推广费", "平台服务费", "店铺租金"],
}


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def add_expense_sheet(wb: Workbook, start: date, days: int, profile: dict, rng: random.Random) -> None:
    ws = wb.create_sheet("支出", 0)
    ws["D1"] = f"=SUBTOTAL(9,D3:D400)"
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
    dv.add("B3:B400")

    row = 3
    # Mid-month company purchase (typical for米线)
    company_day = start + timedelta(days=min(5, days - 1))
    if profile.get("company_purchase"):
        ws.cell(row, 1, company_day)
        ws.cell(row, 2, "公司采购")
        ws.cell(row, 3, "集中订货")
        ws.cell(row, 4, round(rng.uniform(*profile["company_purchase"]), 2))
        ws.cell(row, 5, "月度订货")
        row += 1

    # Rent once
    if profile.get("rent"):
        ws.cell(row, 1, start + timedelta(days=1))
        ws.cell(row, 2, "运营支出")
        ws.cell(row, 3, "店铺租金")
        ws.cell(row, 4, round(profile["rent"], 2))
        row += 1

    # Utilities mid-month
    util_day = start + timedelta(days=min(8, days - 1))
    for name, lo_hi in profile.get("utilities", {}).items():
        ws.cell(row, 1, util_day if name == "电费" else None)
        ws.cell(row, 2, "运营支出")
        ws.cell(row, 3, name)
        ws.cell(row, 4, round(rng.uniform(*lo_hi), 2))
        row += 1

    # Daily-ish small purchases + labor + promo
    for offset in range(days):
        d = start + timedelta(days=offset)
        n = rng.randint(*profile.get("daily_expense_lines", (1, 3)))
        for i in range(n):
            # weighted categories
            pick = rng.random()
            if pick < 0.55:
                l1 = "自行采购"
            elif pick < 0.70:
                l1 = "运营支出"
            elif pick < 0.88:
                l1 = "人员支出"
            else:
                l1 = "公司采购"
            allowed = profile.get("l2_pool", {}).get(l1) or EXPENSE_L2[l1]
            l2 = rng.choice(allowed)
            if l1 == "自行采购":
                amount = round(rng.uniform(*profile["self_purchase_line"]), 2)
            elif l1 == "人员支出":
                amount = round(rng.uniform(*profile["labor_line"]), 2)
            elif l1 == "运营支出":
                amount = round(rng.uniform(*profile["ops_line"]), 2)
            else:
                amount = round(rng.uniform(80, 400), 2)
            ws.cell(row, 1, d if i == 0 else None)
            ws.cell(row, 2, l1)
            ws.cell(row, 3, l2)
            ws.cell(row, 4, amount)
            row += 1


def add_income_fruit(wb: Workbook, start: date, days: int, profile: dict, rng: random.Random) -> None:
    ws = wb.create_sheet("收入", 1)
    headers = ["日期", "星期", "美团", "淘宝", "京东", "其他", "金额", "备注", None, "日期", "类型", "金额", "备注"]
    for c, h in enumerate(headers, 1):
        if h:
            ws.cell(2, c, h)
    ws["J1"] = "回款"
    ws["G1"] = f"=SUM(G3:G{2 + days})"
    ws["L1"] = f"=SUM(L3:L{2 + days})"

    for i in range(days):
        r = 3 + i
        d = start + timedelta(days=i)
        weekend = d.weekday() >= 5
        boost = 1.25 if weekend else 1.0
        mt = round(rng.uniform(*profile["meituan"]) * boost, 2)
        tb = round(rng.uniform(*profile["taobao"]) * boost, 2)
        jd = round(rng.uniform(*profile["jd"]) * boost, 2)
        other = round(rng.uniform(20, 80), 2) if rng.random() > 0.85 else None
        ws.cell(r, 1, d)
        ws.cell(r, 2, WEEKDAYS[d.weekday()])
        ws.cell(r, 3, mt)
        ws.cell(r, 4, tb)
        ws.cell(r, 5, jd)
        if other is not None:
            ws.cell(r, 6, other)
        ws.cell(r, 7, f"=SUM(C{r}:F{r})")

    # Platform settlement mid/late month (perturbed; fruit remittance often sparse)
    for idx, (day_offset, lo, hi, typ) in enumerate(profile.get("remittances", [])):
        rr = 3 + idx
        ws.cell(rr, 10, start + timedelta(days=min(day_offset, days - 1)))
        ws.cell(rr, 11, typ)
        ws.cell(rr, 12, round(rng.uniform(lo, hi), 2))


def add_income_simple(wb: Workbook, start: date, days: int, profile: dict, rng: random.Random) -> None:
    ws = wb.create_sheet("收入", 1)
    for c, h in enumerate(["日期", "星期", "金额", "备注"], 1):
        ws.cell(2, c, h)
    ws["F1"] = "公司回款"
    for c, h in enumerate(["日期", "星期", "金额", "备注"], 6):
        ws.cell(2, c, h)
    ws["C1"] = f"=SUM(C3:C{2 + days})"
    ws["H1"] = f"=SUM(H3:H20)"

    for i in range(days):
        r = 3 + i
        d = start + timedelta(days=i)
        weekend = d.weekday() >= 5
        base = rng.uniform(*profile["daily_total"])
        if weekend:
            base *= 1.15
        ws.cell(r, 1, d)
        ws.cell(r, 2, WEEKDAYS[d.weekday()])
        ws.cell(r, 3, round(base, 2))

    for idx, (day_offset, lo, hi, typ) in enumerate(profile.get("remittances", [])):
        rr = 3 + idx
        ws.cell(rr, 6, start + timedelta(days=min(day_offset, days - 1)))
        ws.cell(rr, 7, WEEKDAYS[(start + timedelta(days=min(day_offset, days - 1))).weekday()])
        ws.cell(rr, 8, round(rng.uniform(lo, hi), 2))
        ws.cell(rr, 9, typ)


def add_income_sqb(wb: Workbook, start: date, days: int, profile: dict, rng: random.Random) -> None:
    ws = wb.create_sheet("收入", 1)
    for c, h in enumerate(["日期", "星期", "金额", "收钱吧", "备注"], 1):
        ws.cell(2, c, h)
    ws["G1"] = "公司回款"
    for c, h in enumerate(["日期", "星期", "金额", "备注"], 7):
        ws.cell(2, c, h)
    ws["C1"] = f"=SUM(C3:C{2 + days},D3:D{2 + days})"
    ws["I1"] = f"=SUM(I3:I12)"

    for i in range(days):
        r = 3 + i
        d = start + timedelta(days=i)
        weekend = d.weekday() >= 5
        base = rng.uniform(*profile["daily_total"])
        if weekend:
            base *= 1.18
        ws.cell(r, 1, d)
        ws.cell(r, 2, WEEKDAYS[d.weekday()])
        ws.cell(r, 3, round(base, 2))
        if rng.random() > 0.72:
            ws.cell(r, 4, round(rng.uniform(*profile.get("sqb_line", (40, 350))), 2))

    for idx, (day_offset, lo, hi, typ) in enumerate(profile.get("remittances", [])):
        rr = 3 + idx
        ws.cell(rr, 7, start + timedelta(days=min(day_offset, days - 1)))
        ws.cell(rr, 8, WEEKDAYS[(start + timedelta(days=min(day_offset, days - 1))).weekday()])
        ws.cell(rr, 9, round(rng.uniform(lo, hi), 2))
        ws.cell(rr, 10, typ)


def add_summary_sheet(wb: Workbook, income_variant: str) -> None:
    ws = wb.create_sheet("汇总", 2)
    ws.merge_cells("A1:H1")
    ws["A1"] = "汇总表（工作假设，非审计净利润）"
    ws["A2"] = "月份"
    ws["B2"] = "支出"
    ws["F2"] = "收入"
    ws["H2"] = "结余"
    ws["B3"] = "公司采购"
    ws["C3"] = "运营支出"
    ws["D3"] = "自行采购"
    ws["E3"] = "人员支出"
    ws["F3"] = "登记收入"
    ws["G3"] = "公司回款"
    ws["H3"] = "当月"
    ws["A4"] = "当月"
    ws["B4"] = "=SUMIFS(支出!D:D,支出!B:B,B3)"
    ws["C4"] = "=SUMIFS(支出!D:D,支出!B:B,C3)"
    ws["D4"] = "=SUMIFS(支出!D:D,支出!B:B,D3)"
    ws["E4"] = "=SUMIFS(支出!D:D,支出!B:B,E3)"
    if income_variant == "fruit":
        ws["F4"] = "=收入!G1"
        ws["G4"] = "=收入!L1"
    elif income_variant == "simple":
        ws["F4"] = "=收入!C1"
        ws["G4"] = "=收入!H1"
    else:
        ws["F4"] = "=收入!C1"
        ws["G4"] = "=收入!I1"
    ws["H4"] = "=F4-(B4+C4+D4+E4)"


def build_file(
    filename: str,
    start: date,
    days: int,
    income_variant: str,
    profile: dict,
    seed: int,
) -> Path:
    rng = random.Random(seed)
    wb = Workbook()
    wb.remove(wb.active)
    add_expense_sheet(wb, start, days, profile, rng)
    if income_variant == "fruit":
        add_income_fruit(wb, start, days, profile, rng)
    elif income_variant == "simple":
        add_income_simple(wb, start, days, profile, rng)
    else:
        add_income_sqb(wb, start, days, profile, rng)
    add_summary_sheet(wb, income_variant)
    path = DEMO / filename
    wb.save(path)
    return path


# Profiles: magnitude aligned to research ledgers, values intentionally perturbed.
PROFILES = {
    "fruit_east": {
        "meituan": (40, 210),
        "taobao": (120, 420),
        "jd": (40, 260),
        "self_purchase_line": (80, 520),
        "labor_line": (80, 220),
        "ops_line": (60, 900),
        "daily_expense_lines": (1, 3),
        "utilities": {"电费": (1200, 1800), "水费": (80, 160), "推广费": (150, 800)},
        "rent": 3500,
        "company_purchase": None,
        "l2_pool": {
            "自行采购": ["鲜果配送", "干果辅料", "包装耗材", "临时买菜"],
            "运营支出": ["电费", "水费", "推广费", "平台服务费", "店铺租金"],
            "人员支出": ["小时工", "兼职补贴"],
            "公司采购": ["集中订货"],
        },
        "remittances": [(14, 4500, 7800, "平台结算")],
    },
    "noodle_plaza": {
        "daily_total": (2100, 3100),
        "self_purchase_line": (40, 320),
        "labor_line": (100, 260),
        "ops_line": (40, 520),
        "daily_expense_lines": (2, 4),
        "utilities": {"电费": (800, 1400), "水费": (120, 260), "推广费": (100, 450)},
        "rent": 9000,
        "company_purchase": (5500, 7800),
        "l2_pool": {
            "自行采购": ["买菜平台", "调料干货", "包装耗材", "临时买菜"],
            "运营支出": ["电费", "水费", "推广费", "平台服务费", "店铺租金"],
            "人员支出": ["小时工", "兼职补贴"],
            "公司采购": ["集中订货", "总部配送"],
        },
        "remittances": [(4, 16000, 22000, "公司回款"), (18, 12000, 18000, "公司回款")],
    },
    "noodle_east": {
        "daily_total": (1600, 2400),
        "sqb_line": (40, 380),
        "self_purchase_line": (60, 340),
        "labor_line": (100, 240),
        "ops_line": (40, 560),
        "daily_expense_lines": (1, 3),
        "utilities": {"电费": (450, 700), "水费": (80, 180), "推广费": (200, 550)},
        "rent": 6500,
        "company_purchase": (5200, 7200),
        "l2_pool": {
            "自行采购": ["买菜平台", "调料干货", "包装耗材", "临时买菜"],
            "运营支出": ["电费", "水费", "推广费", "平台服务费", "店铺租金"],
            "人员支出": ["小时工", "兼职补贴"],
            "公司采购": ["集中订货", "总部配送"],
        },
        "remittances": [(4, 14000, 20000, "公司回款"), (20, 10000, 16000, "公司回款")],
    },
    "noodle_golden": {
        "daily_total": (3200, 5200),
        "sqb_line": (50, 420),
        "self_purchase_line": (70, 380),
        "labor_line": (120, 320),
        "ops_line": (50, 680),
        "daily_expense_lines": (2, 4),
        "utilities": {"电费": (900, 1500), "水费": (150, 280), "推广费": (200, 700)},
        "rent": 12000,
        "company_purchase": (7000, 9800),
        "l2_pool": {
            "自行采购": ["买菜平台", "调料干货", "包装耗材", "临时买菜"],
            "运营支出": ["电费", "水费", "推广费", "平台服务费", "店铺租金"],
            "人员支出": ["小时工", "兼职补贴"],
            "公司采购": ["集中订货", "总部配送"],
        },
        "remittances": [(4, 22000, 32000, "公司回款"), (18, 18000, 28000, "公司回款")],
    },
}


FILES = [
    # filename, start, days, variant, profile_key, seed, chinese_alias
    ("demo_fruit_east_2026_11.xlsx", date(2026, 11, 1), 30, "fruit", "fruit_east", 101, "测试_果切门店A_2026年11月.xlsx"),
    ("demo_noodle_plaza_2026_10.xlsx", date(2026, 10, 1), 31, "simple", "noodle_plaza", 202, "测试_米线门店A_2026年10月.xlsx"),
    ("demo_noodle_plaza_2026_11.xlsx", date(2026, 11, 1), 30, "simple", "noodle_plaza", 203, "测试_米线门店A_2026年11月.xlsx"),
    ("demo_noodle_east_2026_11.xlsx", date(2026, 11, 1), 30, "sqb", "noodle_east", 301, "测试_米线门店B_2026年11月.xlsx"),
    ("demo_noodle_golden_2026_10.xlsx", date(2026, 10, 1), 31, "sqb", "noodle_golden", 401, "测试_米线门店C_2026年10月.xlsx"),
    ("demo_noodle_golden_2026_11.xlsx", date(2026, 11, 1), 30, "sqb", "noodle_golden", 402, "测试_米线门店C_2026年11月.xlsx"),
]


def main() -> None:
    for name, start, days, variant, pkey, seed, alias in FILES:
        path = build_file(name, start, days, variant, PROFILES[pkey], seed)
        print("demo", path.name)
        # Dedicated test folder (user-facing)
        target = TEST / alias
        shutil.copy2(path, target)
        print("test", target.name)
        # Keep samples alias for import UI
        shutil.copy2(path, SAMPLES / alias.replace("测试_", "练习_"))

    readme = """# 系统功能测试台账（脱敏）

本目录专门存放**用于验证系统各功能模块**的 Excel 台账。

## 重要说明

- 版式与真实家庭餐饮台账一致：`支出` / `收入` / `汇总`
- 金额为**脱敏估算数据**，量级参考真实台账结构，但**不是真实经营结果**
- 不修改、不复制 `data/source_copy/` 中的真实文件
- 演示模式启动时会自动导入这些文件，无需手动逐个上传

## 文件与门店

| 文件 | 归属门店 | 收入模板 | 量级参考（脱敏） |
|------|----------|----------|------------------|
| 测试_果切门店A_2026年11月.xlsx | 果切门店A | 渠道拆分 | 日登记约 300–700，月约 1万+ |
| 测试_米线门店A_2026年10/11月.xlsx | 米线门店A | 简单金额 | 日登记约 2–3 千，月约 6–7 万 |
| 测试_米线门店B_2026年11月.xlsx | 米线门店B | 金额+收钱吧 | 日登记约 1.6–2.4 千，月约 6 万级 |
| 测试_米线门店C_2026年10/11月.xlsx | 米线门店C | 金额+收钱吧 | 日登记约 3–5 千，月约 10 万级 |

果切门店A 与 米线门店B 是**两家不同门店、不同业态**，勿合并。

## 如何使用

1. 推荐：双击 `run_demo.bat`（自动装载）
2. 或在「数据导入 → 练习样本」手动选择本目录/同结构样本再导入

生成脚本：`scripts/generate_demo_data.py`
"""
    (TEST / "README.md").write_text(readme, encoding="utf-8")
    (DEMO / "README.md").write_text(
        "Desensitized ledgers mirrored from data/test_ledgers for auto-seed.\n"
        "Not real business results. See data/test_ledgers/README.md.\n",
        encoding="utf-8",
    )
    (SAMPLES / "README.md").write_text(
        "练习导入样本（与 data/test_ledgers 同源脱敏数据）。\n"
        "详见 data/test_ledgers/README.md。\n",
        encoding="utf-8",
    )
    print("done")


if __name__ == "__main__":
    main()
