# 05 — Cross-Report Relationship Analysis

**Goal:** Identify possible links between files/sheets without forcing merges.

---

## 1. File-level relationship (from names + content)

| Dimension | Finding | Confidence |
|-----------|---------|------------|
| Different stores? | File names encode store: 东沙店 / 下沙宝龙 / 杭海金座 | High for naming; store master list still needs confirmation |
| Different brands/business lines? | `蒙自源` vs `百果蜂` | Medium — names differ; income templates also differ |
| Same store across months? | 下沙宝龙 10+11; 杭海金座 10+11 | High |
| Same store, different brands? | 东沙店 exists under both 百果蜂 and 蒙自源 | **Needs confirmation** — same physical store or different counters? |

There is **no store code / UUID** inside sheet columns. Store identity currently depends on **file name**.

---

## 2. Sheet-level relationship (inside one workbook)

For every file:

```text
支出 (line items) ──SUMIFS──► 汇总 (category totals)
收入 (daily + remittance) ──cell refs──► 汇总 (登记收入 / 公司回款)
```

This is a **closed monthly workbook** pattern: detail sheets feed summary sheet.

---

## 3. Possible join keys across reports

| Candidate key | Present? | Usable for cross-store compare? |
|---------------|----------|----------------------------------|
| 日期 | yes (expense/income) | yes, after normalizing Excel serial dates |
| 门店 | only in file name | yes, if parsing rules confirmed |
| 月份 | file name + 汇总月份列 | yes, with caution (history rows mixed) |
| 商品/SKU ID | no | no |
| 订单号 | no | no |
| 一级目录 | yes on 支出 | comparable if taxonomy unified |
| 二级目录 | yes, free text | weak — naming inconsistent |
| 渠道(美团等) | only 百果蜂收入 | not comparable to 蒙自源 files as-is |

---

## 4. Same field name, possibly different口径

| Field name | Where | Risk |
|------------|-------|------|
| `金额` | 支出明细 | expense amount |
| `金额` | 收入左表 | daily registered income? (unknown口径) |
| `金额` | 收入右表/回款 | remittance/collection? |
| `金额` | 百果蜂日合计(公式) | sum of channels |
| `登记收入` | 汇总 | references different income cells by template |
| `公司回款` / `回款` | 收入右侧 / 汇总 | naming similar; 百果蜂 uses `回款`+`类型`, 蒙自源 uses `公司回款` |

**Do not auto-union all `金额` columns.**

---

## 5. Shared categories that may support comparison

### 一级目录 (dropdown, shared list text)

All expense sheets validate against:

`自行采购, 公司采购, 人员支出, 运营支出`

This is the strongest cross-store comparable dimension **if** each store fills them with the same definition.

### 二级目录 (free text; weak consistency)

Examples observed:

| Concept (guess only) | Observed spellings |
|----------------------|--------------------|
| 美团闪购/买菜采购? | `快驴`, `快驴买菜`, `快驴，`, `跨驴`, `买菜` |
| 公司集中订货? | `订货`, `采购`, `公司` |
| 某平台/工具费? | `小蚕` (appears in multiple stores) |
| 房租 | `店铺租金`, `宿舍租金` |
| 果切采购相关? | `果速送`, `百果蜂补缴`, `百果峰补交` (百果蜂 file) |

These are **not** confirmed synonyms.

---

## 6. What can likely be compared later (after confirmation)

Possible after you confirm口径:

1. Same-month expense totals by 一级目录 across stores  
2. Same-month `登记收入` across stores (with template mapping)  
3. Daily income trend within one store/month  
4. Channel mix **only for 百果蜂** (美团/淘宝/京东/其他)

Not supported by current Excel alone:

1. True cross-platform order volume  
2. Unit price / 客单价  
3. Food cost / gross margin  
4. Automatic multi-store consolidated P&L with trusted 结余 (formula口径 conflict)

---

## 7. Overlap / duplication risks

| Risk | Evidence | Implication |
|------|----------|-------------|
| Month-boundary spill | 下沙宝龙10月支出 dates include 2026-09-21 | Importing by file-month may double-count if adjacent month file also contains those days |
| History rows in 汇总 | contain older months as hardcoded values | must not treat every 汇总 history cell as independently verified fact for analytics engine |
| Same store two brands at 东沙 | two files both say 东沙店 | need store master mapping before summing |
| Filename `11-1月` | 百果蜂 | unclear whether Nov only, Nov–Jan, or Nov of year 1 |

---

## 8. Relationship conclusion (conservative)

- **Strong:** within one workbook, `支出`/`收入` → `汇总`  
- **Medium:** files are monthly store reports of the same family workflow  
- **Weak/unconfirmed:** semantic equivalence of income `金额` across brand templates; meaning of 结余; 东沙双品牌是否同店  

No forced merge recommended until questions in `06_business_questions_for_user.md` are answered.
