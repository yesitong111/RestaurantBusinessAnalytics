# 04 — Formula and Calculation Relations

**Rule:** Record formulas and dependencies as found. Do **not** invent business meaning.  
**Method:** openpyxl `data_only=False` for formula text; `data_only=True` for cached calculated values.

Total formula cells across 6 files: **226**.

---

## 1. Formula map by sheet

### 1.1 `支出` sheet (all files: 1 formula each)

| Calc field | Cell | Formula text | Depends on | Cached example | Preliminary note | Open question |
|------------|------|--------------|------------|----------------|------------------|---------------|
| 支出金额合计 | `D1` | `=SUBTOTAL(9,D3:D652)` or `=SUBTOTAL(9,D3:D500)` | `D3:Dn` amount column | e.g. 16633.39 / 52489.18 | Filter-aware sum of expense amounts | Why range end differs (500 vs 652)? Is this “本月支出总计”? |

Detail rows in `D3:` are **values**, not formulas.

---

### 1.2 `收入` sheet — Variant 百果蜂

| Calc field | Cell(s) | Formula text | Depends on | Cached example | Open question |
|------------|---------|--------------|------------|----------------|---------------|
| 当日渠道合计 | `G3:G33` (pattern) | `=SUM(C{r}:F{r})` | 美团+淘宝+京东+其他 | e.g. 589.92 | Is this营业额 / 实收 / 含优惠后金额？ |
| 登记收入总合计 | `G1` | `=SUM(G3:G33)` | daily G column | 14137.63 | Same as 汇总“登记收入”? |
| 回款合计 | `L1` | `=SUM(L3:L33)` | right block amounts | 0 | What is 回款 vs 公司回款 vs 登记收入？ |

No cross-sheet formulas inside `收入` itself.

---

### 1.3 `收入` sheet — Variant 下沙宝龙

| Calc field | Cell | Formula | Depends on | Cached example | Open question |
|------------|------|---------|------------|----------------|---------------|
| 登记收入合计 | `C1` | `=SUM(C3:C40)` | left daily amounts | 66265.35 / 68856.62 | Source system of daily amount? |
| 公司回款合计 | `H1` | `=SUM(H3:H10)` | right remittance amounts | 12315.8 / 34741 | Why much smaller/larger than 登记收入 depending on month? |

Daily `C` cells are typed values (not formulas).

---

### 1.4 `收入` sheet — Variant 东沙店 / 杭海金座

| Calc field | Cell | Formula | Depends on | Cached example | Open question |
|------------|------|---------|------------|----------------|---------------|
| 登记收入合计 | `C1` | `=SUM(C3:C33,D3:D33)` | `金额` + `收钱吧` | 67397.46 / 73043.3 / 103655.34 | Should 收钱吧 be added into 登记收入? |
| 公司回款合计 | `I1` | `=SUM(I3:I6)` | remittance block | 31956 / 58036.26 / 57572.84 | Settlement cycle? |
| 收钱吧回馈合计 | `I8` area | `=SUM(I10:I13)` | lower mini-block | 0 | Is this income, rebate, or fee refund? Not linked into 汇总 |

---

### 1.5 `汇总` sheet — current month row (`当月`, row 4)

#### Expense category formulas (all files, wording equivalent)

| Cell | Formula pattern | Depends on |
|------|-----------------|------------|
| `B4` 公司采购 | `=SUMIFS(支出!D:D,支出!B:B,B3)` | 支出金额 where 一级目录 = header `公司采购` |
| `C4` 运营支出 | `=SUMIFS(...,C3)` | 一级目录 = `运营支出` |
| `D4` 自行采购 | `=SUMIFS(...,D3)` | 一级目录 = `自行采购` |
| `E4` 人员支出 | `=SUMIFS(...,E3)` | 一级目录 = `人员支出` |

This is **cross-sheet** calculation inside the same workbook.

#### Income reference formulas (cell address differs by variant)

| File group | 登记收入 (`F4`) | 公司回款 (`G4`) |
|------------|-----------------|-----------------|
| 百果蜂东沙 | `=收入!G1` | `=收入!L1` |
| 下沙宝龙 | `=收入!$C$1` | `=收入!$H$1` |
| 东沙店 / 杭海金座 | `=收入!C1` | `=收入!I1` |

#### Balance formulas — **inconsistent / incomplete**

| File group | `H4` 结余-当月 | Observed formula / state | Implied arithmetic (literal only) |
|------------|----------------|---------------------------|-----------------------------------|
| 下沙宝龙 10/11 | has formula | `=G4-C4-D4-E4` | 公司回款 − 运营支出 − 自行采购 − 人员支出 |
| 百果蜂 / 东沙店 / 杭海金座 | often empty | no formula in `H4` | cannot compute from formula |
| many files | `I4` | `=H4` | cumulative mirrors current when H4 blank => 0 |

**Critical observation (not a conclusion):**  
下沙宝龙 “当月结余” formula **does not subtract `B4` 公司采购**, and **does not use `F4` 登记收入**.  
So even if Excel math is clear, **business definition of 结余 is unconfirmed**.

---

### 1.6 `汇总` history rows

Examples from 下沙宝龙 / 杭海金座:

- Monthly balance pattern: `=G{n}-C{n}-D{n}-E{n}`
- Cumulative: first history `=H5`; later `=I{n-1}+H{n}`

But many category/income cells in history rows are **hardcoded numbers**, not linked to other month files.

Also observed suspicious hardcoded value:

- 杭海金座 summary `8月份` 公司回款 cached as `7223701` (orders of magnitude larger than nearby months) — likely data error; **do not use as trusted KPI**.

---

## 2. Dependency diagram (single workbook)

```text
支出!B(一级目录), 支出!D(金额)
        │
        ▼
汇总!B4:E4  = SUMIFS by category
        │
收入 left daily amounts ──► 收入 top total (C1/G1)
        │                        │
        │                        ▼
收入 remittance amounts ──► 收入 remittance total (H1/I1/L1)
                                 │
                                 ▼
                          汇总!F4, 汇总!G4
                                 │
                                 ▼
                    汇总!H4 结余 (only in some files)
                                 │
                                 ▼
                           汇总!I 累计结余
```

No dependency found between different store files.

---

## 3. What is manual vs formula

| Data | Manual entry (observed) | Formula-generated (observed) |
|------|-------------------------|------------------------------|
| 支出明细日期/目录/金额/备注 | yes | no |
| 支出 D1 合计 | no | yes |
| 收入渠道/日金额/回款明细 | yes (typed) | no |
| 收入日合计/顶部合计 | no | yes |
| 汇总当月四类支出 | no | yes (from 支出) |
| 汇总当月登记收入/公司回款 | no | yes (from 收入 totals) |
| 汇总历史月份大多数格子 | yes (paste/type) | partial formulas on 结余 only |

---

## 4. Formula reading caveats

1. Cached values were readable for these files (Excel had calculated them before copy).
2. If a future file lacks cached values, `data_only=True` may return `None` even when formula exists — must always inspect formula mode.
3. `SUBTOTAL(9, ...)` ignores rows hidden by filter; plain `SUM` does not. Import logic later must decide which behavior to reproduce.
4. No external links detected; formulas are workbook-internal only.

---

## 5. Calculations that are **not** present

These were **not** found as Excel formulas in current files:

- 客单价 = 销售额 / 订单量
- 毛利 / 净利
- 库存消耗成本
- 跨门店汇总
- 数量 × 单价 (expense lines store only金额, no qty/unit price columns)
