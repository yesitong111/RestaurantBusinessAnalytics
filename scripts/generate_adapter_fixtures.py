# -*- coding: utf-8 -*-
"""Generate divergent / broken ledgers for adapter e2e tests (synthetic only)."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "test_ledgers"
OUT.mkdir(parents=True, exist_ok=True)


def build_divergent_simple() -> Path:
    """Column names/order differ from legacy simple_total template."""
    wb = Workbook()
    ws = wb.active
    ws.title = "支出"
    ws.append([None, None, None, None, None])
    ws.append(["业务日期", "一级分类", "明细项目", "金额(元)", "说明"])
    start = date(2026, 11, 1)
    for i in range(10):
        d = start + timedelta(days=i)
        ws.append([d, "自行采购", "买菜平台", round(120 + i * 3.5, 2), "合成"])
        ws.append([None, "人员支出", "小时工", 100, None])
    # income sheet with remittance on right under different headers
    wi = wb.create_sheet("收入")
    wi.append([None] * 10)
    wi.append(["营业日", "周几", "当日营业额", "备注", None, "到账日期", "回款类型", "回款金额", "备注"])
    weekdays = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
    for i in range(10):
        d = start + timedelta(days=i)
        row = [d, weekdays[d.weekday()], round(2100 + i * 40, 2), None, None, None, None, None, None]
        if i == 3:
            row[5] = d
            row[6] = "公司回款"
            row[7] = 8500
        wi.append(row)
    ws2 = wb.create_sheet("汇总")
    ws2["A1"] = "汇总（合成分歧模板）"
    path = OUT / "测试_分歧列名_米线门店A_2026年11月.xlsx"
    wb.save(path)
    return path


def build_missing_amount() -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "支出"
    ws.append([None] * 5)
    ws.append(["日期", "一级目录", "二级目录", "备注"])  # no amount
    ws.append([date(2026, 11, 1), "自行采购", "买菜平台", "缺金额列"])
    wi = wb.create_sheet("收入")
    wi.append([None] * 4)
    wi.append(["日期", "星期", "备注"])  # no amount
    wi.append([date(2026, 11, 1), "星期一", "缺金额"])
    wb.create_sheet("汇总")["A1"] = "异常样例"
    path = OUT / "测试_缺必要字段_异常样例.xlsx"
    wb.save(path)
    return path


def main() -> None:
    print(build_divergent_simple())
    print(build_missing_amount())


if __name__ == "__main__":
    main()
