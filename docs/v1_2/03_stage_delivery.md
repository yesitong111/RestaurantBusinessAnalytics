# V1.2 分阶段交付记录

## Stage A — UI 设计规范与共享组件

- `docs/v1_2/ui_design_system.md`
- `restaurant_analytics/ui_utils.py`、`config.py`（COLUMN_LABELS / KPI_HELP）
- 组件：KPI、解释、页头、筛选、空状态、数据来源提示、Plotly 主题、中文表头、质量标签、导出

## Stage B — 经营总览

- `views/dashboard.py`：统一筛选、四 KPI、趋势/对比/构成图、汇总表、批次与质量入口

## Stage C — 门店 / 收入 / 支出

- `views/store_analysis.py` / `income_analysis.py` / `expense_analysis.py`
- 明细下钻与导出；业态独立；登记收入与回款分列

## Stage D — 数据管理与安全

- 导入 / 质量 / 历史强化；`db_admin` + `backup_service`
- `RBA_DATA_MODE` 演示/本地隔离；`run_demo.bat` / `run_local.bat`
- 备份同秒文件名冲突修复（微秒 + prerestore 专用名）

## Stage E — 作品集与文档

- `docs/portfolio/product_case_study.md`
- `docs/user_guide.md` / `docs/technical_documentation.md`
- `docs/portfolio/screenshots/README.md`（人工截图清单）
- `README.md` 升级至 V1.2

## 测试

`python -m pytest -q` → **9 passed**（原 6 + V1.2 备份/模式相关）

## 未自动完成

- 七张整页 PNG 需按截图说明在演示模式下人工采集（未用假图冒充）
