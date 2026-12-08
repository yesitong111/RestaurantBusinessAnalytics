# 01 — Source Excel Inventory

**Project:** Multi-Store Restaurant Business Analytics System  
**Stage:** Read-only data research (no system development)  
**Analyzed path:** `data/source_copy/`  
**Analysis date:** 2026-03-08  
**Rule:** Original Excel files were opened read-only and **not modified**.

---

## 1. File count

| # | File name | Format | Size (bytes) | SHA256 (first 16) | Sheets | Formula cells |
|---|-----------|--------|--------------|-------------------|--------|---------------|
| 1 | `百果蜂（东沙店）26年11-1月.xlsx` | `.xlsx` | 22,621 | `817d5e28d7284d44...` | 3 | 41 |
| 2 | `蒙自源(下沙宝龙）26年10月.xlsx` | `.xlsx` | 23,074 | `d134d4f3946b94c6...` | 3 | 55 |
| 3 | `蒙自源(下沙宝龙）26年11月.xlsx` | `.xlsx` | 23,190 | `811d6faad18eb8af...` | 3 | 55 |
| 4 | `蒙自源（东沙店）26年11月.xlsx` | `.xlsx` | 21,437 | `0a7b4f97be41a66c...` | 3 | 11 |
| 5 | `蒙自源（杭海金座）26年10月.xlsx` | `.xlsx` | 21,803 | `4b45e809ddf7372b...` | 3 | 32 |
| 6 | `蒙自源（杭海金座）26年11月.xlsx` | `.xlsx` | 22,288 | `aeebbdaf9c91c76d...` | 3 | 32 |

**Total:** **6** Excel workbooks, **18** sheets, **226** formula cells (across all files).

No `.xls` / `.csv` files were present in `data/source_copy/` at analysis time.

---

## 2. Naming pattern (from file names only)

Observed pattern:

`{品牌}（{门店}）{年份缩写}年{月份}.xlsx`

| Brand (from name) | Store (from name) | Period (from name) |
|-------------------|-------------------|--------------------|
| 百果蜂 | 东沙店 | `26年11-1月`（写法特殊，待确认） |
| 蒙自源 | 下沙宝龙 | 26年10月 / 26年11月 |
| 蒙自源 | 东沙店 | 26年11月 |
| 蒙自源 | 杭海金座 | 26年10月 / 26年11月 |

**Not assumed:** whether “蒙自源” and “百果蜂” are different legal entities, brands only, or different business lines of the same family business.

---

## 3. Common workbook structure

Every file contains the **same three sheet names**:

1. `支出`
2. `收入`
3. `汇总`

No hidden sheets were detected. No workbook-defined names. No external workbook links detected by openpyxl.

---

## 4. Rough data coverage (from cell values, not assumptions)

| File | Expense dated rows range (where date filled) | Income left-panel date samples |
|------|-----------------------------------------------|--------------------------------|
| 百果蜂东沙 11-1月 | 2026-11-03 ~ 2026-12-02 | 2026-11-01 ~ 2026-12-01 |
| 蒙自源下沙宝龙 10月 | 2026-09-21 ~ 2026-11-01 | 2026-10-01 ~ 2026-11-01 |
| 蒙自源下沙宝龙 11月 | 2026-11-02 ~ 2026-12-02 | 2026-11-01 ~ 2026-12-01 |
| 蒙自源东沙 11月 | 2026-11-01 ~ 2026-12-02 | 2026-11-01 ~ 2026-11-30 |
| 蒙自源杭海金座 10月 | 2026-10-06 ~ 2026-11-01 | 2026-10-01 ~ 2026-10-31 |
| 蒙自源杭海金座 11月 | 2026-11-02 ~ 2026-12-02 | mixed / irregular (see quality notes) |

---

## 5. Integrity notes from inventory stage

1. Source files remain untouched; hashes recorded for later duplicate-import detection design.
2. Real business amounts appear in sheets; this inventory intentionally lists structure more than full amount dumps.
3. Bracket characters in file names are inconsistent: `(` vs `（`, `)` vs `）`.

---

## 6. Related docs

- `02_sheet_structure_analysis.md`
- `03_field_dictionary_draft.xlsx`
- `04_formula_and_calculation_relations.md`
- `05_cross_report_relationship_analysis.md`
- `06_business_questions_for_user.md`
