# V1.1 Upgrade Plan

## Current-state check (2026-03-08)

| Area | Status |
|------|--------|
| Git | `main` clean vs origin @ `3ab656c` |
| Pages | Dashboard / Import / Quality / History |
| DB | stores, batches, expense_lines, income_daily, income_remittance, quality_issues |
| Demo | 6 synthetic workbooks, 3 income templates |
| Tests | `tests/test_demo_pipeline.py` (4 cases) |
| Source Excel | present under `data/source_copy/` (gitignored), untouched |

## Metric / model issues to keep visible (not hide behind UI)

1. **登记收入跨模板不可视为完全同口径**：`fruit_channels` / `simple_total` / `total_plus_sqb` 仅在工作假设下统一为 `amount_registered`。
2. **登记收入 ≠ 公司回款**：必须分开展示，禁止合并成“总收入”。
3. **V1 看板中的“结余(工作假设)”**：V1.1 主 KPI **不再作为第四张主卡片**；可在口径说明中保留，避免被误解为净利润。
4. **采购金额 ≠ 食材成本**；无库存/配方时不做毛利。
5. **东沙米线与东沙果切** 必须保持独立门店。

## Navigation (V1.1)

经营分析：经营总览 / 门店分析 / 收入分析 / 支出分析  
数据管理：数据导入 / 数据质量 / 导入历史  
系统说明：指标口径说明  

## Implementation stages

1. Shared UI kit + analytics query helpers + metrics dictionary  
2. Rebuild 经营总览  
3. Add 门店 / 收入 / 支出 pages  
4. Renumber data-management pages + glossary page  
5. Tests, README, portfolio docs, screenshots  
6. Git checkpoint commits per stage  

## Constraints

- No overwrite of import/quality/history capabilities  
- No edits to real Excel in `data/source_copy/`  
- Continue demo data only for product demo  
- Streamlit + CSS + Plotly only（no React migration）
