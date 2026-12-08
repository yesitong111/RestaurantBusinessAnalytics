# Stage Status: V1 Runnable Prototype

**Updated:** 2026-03-08  
**Path:** `G:\RestaurantBusinessAnalytics`

## Completed

1. Excel research docs under `docs/data_research/`
2. Confirmed: 蒙自源东沙 ≠ 百果蜂东沙（米线 vs 果切）
3. Desensitized demo workbooks in `data/demo/`
4. SQLite + import/quality/history/dashboard Streamlit app
5. Tests passing for template detection + duplicate import guard

## How to run

```powershell
cd G:\RestaurantBusinessAnalytics
$env:PYTHONPATH = "G:\RestaurantBusinessAnalytics"
streamlit run restaurant_analytics\app.py
```

## Notes

- Real files in `data/source_copy/` are untouched
- Dashboard metrics use working assumptions documented in `docs/calculation_rules_v1.md`
