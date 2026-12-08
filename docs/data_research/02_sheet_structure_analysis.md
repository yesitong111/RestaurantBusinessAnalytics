# 02 — Sheet Structure Analysis

**Scope:** All 6 workbooks in `data/source_copy/`  
**Method:** openpyxl formula mode + data_only cached values  
**Constraint:** Structure facts only; business meanings marked for confirmation.

---

## A. Sheet: `支出` (Expense)

### Common layout (all 6 files)

| Item | Observation |
|------|-------------|
| Used range | about `A1:E73` (杭海金座11月 to `E76`) |
| Header row | **Row 2** |
| Title/total row | **Row 1** (mostly empty except `D1` formula total) |
| Data start | **Row 3** |
| Columns | A 日期 / B 一级目录 / C 二级目录 / D 金额 / E 备注 |
| Merged cells | none |
| Hidden rows/cols | none |
| AutoFilter | yes (e.g. `A2:E67` / `A2:E71` / `A2:E76`) |
| Freeze panes | `D3` |
| Data validation | list on `B3:B73`: `自行采购,公司采购,人员支出,运营支出` |
| Blank rows | trailing blank rows common in reserved range |

### Header exact text (row 2)

`日期 | 一级目录 | 二级目录 | 金额 | 备注`

### How rows look in practice

- Many expense lines have **blank date** while category/amount filled — likely same-day continuation, but **not confirmed**.
- `备注` almost always empty.
- `二级目录` is free text (not dropdown); naming is inconsistent across stores/days.

### Expense data row counts (non-empty rows from row 3)

| File | Approx. expense lines |
|------|------------------------|
| 百果蜂东沙 | 48 |
| 下沙宝龙10月 | 45 |
| 下沙宝龙11月 | 51 |
| 东沙店11月 | 59 |
| 杭海金座10月 | 42 |
| 杭海金座11月 | 74 |

---

## B. Sheet: `收入` (Income) — three layout variants

> Important: sheet name is the same, but **column design differs by brand/store**. Do not merge blindly.

### Variant 1 — 百果蜂（东沙店）

**Left block (daily channel income):**

| Col | Header (row 2) |
|-----|----------------|
| A | 日期 |
| B | 星期 |
| C | 美团 |
| D | 淘宝 |
| E | 京东 |
| F | 其他 |
| G | 金额 |
| H | 备注 |

**Gap:** column I empty  

**Right block (labeled `回款` in I1/J1 area):**

| Col | Header (row 2) |
|-----|----------------|
| J | 日期 |
| K | 类型 |
| L | 金额 |
| M | 备注 |

- Row1 `G1` = sum of daily `金额`
- Row1 `L1` = sum of refund/collection amounts (cached 0 in this file)
- Daily `G` cells are formulas `=SUM(C:F)` for that row
- Freeze: `C17`
- No data validation found

### Variant 2 — 蒙自源（下沙宝龙）10/11月

**Left block:**

| Col | Header |
|-----|--------|
| A | 日期 |
| B | 星期 |
| C | 金额 |
| D | 备注 |

**Right block title in F1:** `公司回款`

| Col | Header |
|-----|--------|
| F | 日期 |
| G | 星期 |
| H | 金额 |
| I | 备注 |

- `C1 = SUM(C3:C40)`
- `H1 = SUM(H3:H10)`
- No channel columns (美团/淘宝/京东)
- No `收钱吧` column

### Variant 3 — 蒙自源（东沙店 / 杭海金座）

**Left block:**

| Col | Header |
|-----|--------|
| A | 日期 |
| B | 星期 |
| C | 金额 |
| D | 收钱吧 |
| E | 备注 |

**Right upper block:** `公司回款` (cols G–J)  
**Right lower block:** `收钱吧回馈` (appears around row 8–9 as a second mini table)

- `C1 = SUM(C3:C33,D3:D33)` — totals **金额 + 收钱吧**
- `I1 = SUM(I3:I6)` — 公司回款 total
- Extra formula `=SUM(I10:I13)` under 收钱吧回馈 (cached 0 in samples)

### Income quality anomalies observed

1. **杭海金座 11月** income `C3` value is text: `237个.24` (not a number).
2. Same file shows **date disorder** in left panel (e.g. 11-01 then jumps to earlier October serials in subsequent rows) — needs business explanation; may be copy/paste issue.
3. **下沙宝龙 10月** left income amounts start blank for early October days, first amount around 10-07 area.
4. Right-side 公司回款 is sparse (few rows), not daily.

---

## C. Sheet: `汇总` (Summary)

### Layout (all files, with merged header cells)

| Item | Observation |
|------|-------------|
| Title | `A1:H1` merged = `汇总表` |
| Header band | rows 2–3, multi-level merged headers |
| Current month row | row 4 label `当月` |
| History rows | row 5+ month labels (`1月份` / `9月` etc., naming inconsistent) |
| Merged | `A1:H1`, `A2:A3`, `B2:E2`(支出), `F2:G2`(收入), `H2:I2`(结余) |
| Hidden rows/cols | none |
| Data validation | none |

### Header meaning (structural, not final business definition)

Row3 subheaders under 支出/收入/结余:

`公司采购 | 运营支出 | 自行采购 | 人员支出 | 登记收入 | 公司回款 | 当月 | 累计`

### Structural differences between files

| File group | `当月` row formulas | History month values |
|------------|--------------------|----------------------|
| 下沙宝龙 10/11 | full SUMIFS + 结余公式 `G-C-D-E` | many hardcoded month rows + cumulative formulas |
| 杭海金座 10/11 | SUMIFS for expense/income refs; **H4(当月结余) empty** | many hardcoded values; some 结余 formulas on history rows |
| 东沙店(蒙自源) 11 | SUMIFS + income refs; **H4 empty**; `I4=H4` | mostly empty history placeholders |
| 百果蜂东沙 | same pattern as 东沙店; H4 empty | sparse history (e.g. some values in 8月份 row) |

### Extra columns on the right

Some files (esp. 下沙宝龙) have additional labels/values around columns K–L (e.g. `8.1-8.31`, numeric amounts). **Purpose unclear** — do not treat as confirmed KPI.

---

## D. Cross-sheet calculation existence

Yes — inside each workbook:

- `汇总!B4:E4` aggregate `支出` by `一级目录` via `SUMIFS`
- `汇总!F4` / `G4` reference `收入` top totals
- No formulas were found that reference **another workbook file**

---

## E. What these sheets are *structurally* used for (pending confirmation)

| Sheet | Structural role (pending confirmation) |
|-------|-----------------------------------------|
| 支出 | Line-item expense log with 2-level category |
| 收入 | Daily income register + separate remittance/collection block |
| 汇总 | Month snapshot combining categorized expense + income totals + balance fields |

---

## F. Not present in these Excel files

Based on current files only:

- No order count / ticket count fields
- No SKU-level sales detail (except expense item names)
- No inventory / recipe / wastage sheets
- No Meituan/闪购/点桌码 raw export sheets
- No explicit store-id column inside sheets (store comes from **file name**)
