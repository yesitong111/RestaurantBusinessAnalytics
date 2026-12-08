# V1.2 Implementation Plan

**Goal:** Productize V1.1 (UX / analytics interaction / UI system / portfolio quality)  
**Constraints:** keep architecture; keep import/quality/history; no real Excel edits; no React; **no auto git push**

---

## Stage A — Design system & shared UI kit (no page logic rewrite)

Deliverables:

- `docs/v1_2/ui_design_system.md` (colors, type, spacing, cards, tables, charts, buttons, status)
- Expand `restaurant_analytics/ui_utils.py`:
  - KPI card helper with caption / help text
  - empty-state component
  - demo + data-source meta strip (更新时间 / 覆盖范围 / 演示数据)
  - consistent Plotly colorway + chart wrapper
  - Chinese column rename helpers for tables

Exit criteria: style helpers exist and are importable; no behavior change required yet.

---

## Stage B — 经营总览 polish

- Unified filter bar: date range + stores + data source label + updated_at  
- Ensure **one filtered frame** feeds KPI + all charts + bottom tables (already mostly true; harden)  
- KPI cards with short explanations  
- Better empty state when filter yields no rows  
- Add “查看明细” expanders (store summary → related income/expense sample) instead of fragile chart click  
- Optional jump hint to 数据质量 when warnings exist  

Exit criteria: dashboard visual+copy upgraded; filters consistent across KPI/charts.

---

## Stage C — 门店 / 收入 / 支出 interaction

**门店分析**

- Stronger template/口径 callout  
- L2 expense ranking for selected store  
- Detail tables with Chinese headers + search  
- Cross-format comparability note  

**收入分析**

- Keep 登记收入 / 公司回款 split  
- Add search on detail table; month/day summaries; export retained/improved  
- Channel chart only when `fruit_channels` present  

**支出分析**

- Keep four L1 categories; show “无数据” for missing L1 without fabricating  
- Search/sort on detail; export  

Shared: extract small `views/_components.py` for table panel + export button to reduce duplication.

---

## Stage D — 数据管理 UX (preserve logic)

**导入**

- Clearer upload guidance, sheet preview, field-mapping explanation (read-only mapping notes)  
- Stronger error/issue presentation before confirm  

**历史**

- Richer columns already mostly present; add revoke impact warning (rows / coverage / store)  
- Confirm checkbox before revoke  

**质量**

- Link-style guidance to open history/import; severity filters kept  

---

## Stage E — Docs, real-data plan, portfolio, tests

1. `docs/v1_2/real_data_onboarding_plan.md`  
2. Refresh `docs/metrics_dictionary.md` (V1.2 tag; sync glossary page)  
3. Expand `docs/portfolio/product_case_study.md` to PM-grade case  
4. Screenshot ops guide + attempt local capture if environment allows; **never claim PNGs exist if not**  
5. Tests: filter consistency helper, empty-state path, export path, revoke impact fields; keep existing 6 green  
6. README V1.2 runbook  

Git: local commits per stage OK; **push only when user asks**.

---

## Explicit non-goals

- Platform API / Meituan connectors  
- True food-cost / margin / 客单价  
- Changing SUMIFS/结余 business meaning without confirmation  
- Uploading real ledgers to GitHub / external AI  

---

## Suggested order of work

1. Audit ✅ (`01_current_system_audit.md`)  
2. Plan ✅ (this file)  
3. Stage A → B → C → D → E  
4. After each stage: short report to user before continuing  
