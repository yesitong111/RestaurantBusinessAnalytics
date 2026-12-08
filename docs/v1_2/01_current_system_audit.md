# V1.2 Current System Audit

**Audit date:** 2026-03-08  
**Workspace:** `G:\RestaurantBusinessAnalytics`  
**Basis:** actual files in workspace (not prior chat summary alone)

---

## 0. Environment snapshot

| Item | Observed |
|------|----------|
| Git branch | `main` @ `3e704ff`, tracking `origin/main`, clean |
| Streamlit | **1.68.0** (supports `st.navigation`) |
| Pandas | 2.2.2 |
| Plotly | 5.22.0 |
| Openpyxl | 3.1.2 |
| Requirements pin | `streamlit>=1.36.0` etc. |
| Tests | **6 passed** (`test_demo_pipeline` + `test_analytics_v11`) |
| Demo Excel | 6 files under `data/demo/` |
| Real Excel | present under `data/source_copy/` (gitignored patterns OK) |
| Screenshots | no PNG UI screenshots yet; large Plotly HTML + CSV + README only |

---

## 1. What is already implemented

### 1.1 Product surface

Grouped navigation via `restaurant_analytics/app.py` + `st.navigation`:

- 经营分析：经营总览 / 门店分析 / 收入分析 / 支出分析  
- 数据管理：数据导入 / 数据质量 / 导入历史  
- 系统说明：指标口径说明  

Legacy `pages/*.py` multipage files removed; logic lives in `restaurant_analytics/views/`.

### 1.2 Data pipeline

| Module | Role |
|--------|------|
| `core/excel_reader.py` | workbook inspect, formula scan, template detect helpers |
| `core/data_mapper.py` | parse 支出/收入/回款；3 income templates |
| `core/data_cleaner.py` | trim / L2 alias normalize |
| `core/data_validator.py` | quality issues |
| `core/import_service.py` | preview → confirm → hash duplicate guard → revoke → demo seed |
| `core/calculation.py` | metric rule notes + batch summarize |
| `core/analytics.py` | DB loaders, KPI snapshot, store summary, channel breakdown |
| `database/schema.sql` + `db_manager.py` | stores / batches / expense / income / remittance / quality |

### 1.3 Analysis pages (functional but product-thin)

- Dashboard: shared filters → KPI → 4 charts → summary / batches / issues  
- Store: single-store drilldown + channel/sqb conditional blocks  
- Income / Expense: trends, comparisons, CSV export  
- Import / Quality / History: end-to-end batch workflow retained  
- Metrics page reads `docs/metrics_dictionary.md`

### 1.4 Safety / demo

- Demo banner helper in `ui_utils.page_header`  
- `.gitignore` excludes real `source_copy/**`, `processed/**`, `*.db`, generic `*.xlsx` (demo allowed)  
- Metrics dictionary already forbids 净利润 / 客单价 / 毛利 fake metrics  

---

## 2. What is still rudimentary (V1.2 opportunity)

| Area | Gap |
|------|-----|
| Design system | COLORS/CSS exist but incomplete; no formal design-token doc; KPI cards lack per-metric help text |
| Filter UX | filters work per page, but **not shared across pages**; no “数据来源/演示模式” explicit selector beyond banner |
| Empty states | mostly `st.warning` / `st.info`; inconsistent; early `return` can hide page chrome |
| Tables | raw `st.dataframe`; limited search/sort/pagination UX; column naming still English DB fields in places |
| Drill-down | no stable chart→明细 linkage; no “查看明细” panels tied to selected store/category |
| Import UX | works, but weak field-mapping explanation / onboarding copy / impact preview |
| History revoke | revoke succeeds, but **impact scope warning is thin** (no row counts / date range reminder before confirm) |
| Portfolio | case study still V1.1-level brevity; **no PNG screenshots** of UI |
| Chart polish | Plotly Express defaults + light styling; color system not consistently applied to all charts |
| Duplication | chart building / filter / empty-state / export patterns repeated across views |

---

## 3. Metric口径 risks (must keep visible)

1. **`amount_registered` unifies 3 templates** (`fruit_channels` / `simple_total` / `total_plus_sqb`) under a working assumption — cross-store bars are convenient but **not fully comparable**.  
2. **登记收入 ≠ 公司回款** — currently separated (good); must not regress into “总收入”.  
3. **`kpi_snapshot` still computes `balance_working_assumption`** internally — not shown as main KPI (good), but any future UI must not label it 净利润.  
4. **Expense date forward-fill** is a working assumption; can shift daily expense trends.  
5. **Channel / 收钱吧** only valid for matching templates; zero-fill would be misleading (current code mostly avoids this — keep).  
6. **Demo amounts are synthetic** — portfolio must never claim live multi-store production usage.

---

## 4. UI issues to improve in V1.2

1. Visual language still “styled Streamlit”, not yet a cohesive SaaS dashboard kit.  
2. Sidebar looks plain; section hierarchy OK, but page titles/subtitle spacing vary.  
3. KPI area uses default `st.metric` without explanation tooltips / help captions per card.  
4. Grid density uneven; some pages feel stacked rather than composed.  
5. Tables expose internal field names (`biz_date`, `template_type`, `date_filled`).  
6. Empty filter results vs “no import yet” messaging not differentiated enough.  
7. Background uses a light gradient (acceptable) but should stay subtle per V1.2 brief.  
8. Portfolio screenshot pipeline incomplete (Cursor-hidden window previously blocked capture).

---

## 5. Structural / code-quality notes

| Finding | Severity | Note |
|---------|----------|------|
| Repeated chart+filter boilerplate in 4 analysis views | Medium | Extract shared helpers in V1.2, avoid full rewrite |
| `init_db()` called in nearly every `render()` | Low | Fine for Streamlit; could centralize once in app entry |
| `pages/` leftover `.gitkeep` + README | Low | Harmless; keep to avoid accidental multipage revival |
| Large Plotly HTML under screenshots (gitignored) | Low | Prefer PNG instructions over committing MB HTML |
| CSV exports go to `data/exports/` (gitignored) | OK | Correct for safety |
| No automated UI screenshot test | Medium for portfolio | Provide manual capture checklist |

**Do not do in V1.2:** React migration, schema break, changing unconfirmed business formulas, deleting import/quality/history.

---

## 6. Audit conclusion

V1.1 is a **runnable,口径-aware MVP** with correct architectural bones.  
V1.2 should be a **productization pass**: design system, interaction polish, table/export UX, stronger empty states & revoke warnings, deeper portfolio packaging — **not a rewrite**.

Next document: `docs/v1_2/02_implementation_plan.md`
