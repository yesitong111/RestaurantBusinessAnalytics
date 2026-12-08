# Stage Status: V1.1 Analytics Product Upgrade

**Updated:** 2026-03-08  
**Path:** `G:\RestaurantBusinessAnalytics`

## Completed in V1.1

1. Grouped SaaS navigation (经营分析 / 数据管理 / 系统说明)
2. Redesigned 经营总览 KPIs + charts from SQLite
3. New pages: 门店分析 / 收入分析 / 支出分析 / 指标口径说明
4. Preserved 数据导入 / 数据质量 / 导入历史
5. Demo-data banner on all pages
6. Metrics dictionary + portfolio case study
7. Tests: 6 passed

## How to run

```powershell
cd G:\RestaurantBusinessAnalytics
$env:PYTHONPATH = "G:\RestaurantBusinessAnalytics"
streamlit run restaurant_analytics\app.py
```

## Notes

- Real Excel in `data/source_copy/` untouched
- UI screenshots: see `docs/portfolio/screenshots/README.md`
