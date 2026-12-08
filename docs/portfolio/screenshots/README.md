# Screenshots

本目录用于作品集页面截图与图表导出。

## 已自动导出

运行：

```powershell
$env:PYTHONPATH = "G:\RestaurantBusinessAnalytics"
python scripts\export_portfolio_charts.py
```

会生成交互式 HTML 图表与门店汇总 CSV（基于脱敏演示数据）。

## 完整 UI 截图建议

1. 启动系统：`streamlit run restaurant_analytics\app.py`
2. 依次打开：经营总览 / 门店分析 / 收入分析 / 支出分析 / 指标口径说明
3. 将截图保存为：
   - `01_dashboard.png`
   - `02_store_analysis.png`
   - `03_income_analysis.png`
   - `04_expense_analysis.png`
   - `05_metrics_glossary.png`

截图中请保留顶部「当前为脱敏演示数据」提示。
