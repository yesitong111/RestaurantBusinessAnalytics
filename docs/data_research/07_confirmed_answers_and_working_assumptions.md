# 07 — Confirmed Answers & Working Assumptions (V1)

**Updated:** 2026-03-08

## Confirmed by user

| ID | Answer |
|----|--------|
| B2 | `蒙自源（东沙店）` 与 `百果蜂（东沙店）` **不是同一家门店** |
| B3 | 蒙自源 = **米线**；百果蜂 = **果切** |
| Other questions | 用户暂不清楚；同意先按合理工作假设推进，优先跑通功能 |
| Data safety | **不修改** `data/source_copy/` 原文件；用脱敏演示数据跑通系统 |

## Working assumptions for V1 (can revise later)

1. One workbook ≈ one store × one month ledger (`支出` / `收入` / `汇总`).
2. Store identity = **品牌 + 店名**（物理地址同名也不合并）。
3. Expense blank dates → forward-fill previous non-empty date within the sheet.
4. Expense `一级目录` uses the dropdown four categories as-is.
5. Income left-side daily amount = **登记收入** working definition (not claimed as settlement profit).
6. For 东沙/杭海 template, `登记收入合计 = SUM(金额, 收钱吧)` matching Excel formula.
7. Right-side remittance block = **公司回款** (cash-in), tracked separately from 登记收入.
8. Dashboard “结余(工作假设)” = `登记收入 - 支出合计(四类之和)`，明确标注为工作假设，不是财务审计结论。
9. Excel 下沙宝龙公式 `回款-运营-自行-人员` 仅保留说明，V1 默认不作为唯一结余口径。
10. Demo data in `data/demo/` uses fictional store names and perturbed amounts for portfolio/desensitization.

## Demo store mapping (fictional)

| Demo store_code | Demo display name | Business type | Mirrors template of |
|-----------------|-------------------|---------------|---------------------|
| fruit_east | 鲜切果坊·东沙店 | 果切 | 百果蜂东沙 收入版式 |
| noodle_plaza | 云起米线·下沙店 | 米线 | 蒙自源下沙宝龙 收入版式 |
| noodle_east | 云起米线·东沙店 | 米线 | 蒙自源东沙 收入版式 |
| noodle_golden | 云起米线·金座店 | 米线 | 蒙自源杭海金座 收入版式 |
