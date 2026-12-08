# V1.3 升级交付说明

**交付日期：** 2026-12-08  
**基线：** V1.2（保留架构，不 React 重写）

---

## 1. 本版本完成内容

| 阶段 | 内容 |
|------|------|
| A | V1.2 审计、实施计划、适配架构、真实数据就绪清单 |
| B | 数据适配中心（结构识别 + 推荐映射 + 人工确认 + 模板保存） |
| C | source_files / mapping_templates / 批次 provenance 字段 / source_sheet |
| D | 质量四级（含 assumption）；阻断错误默认禁入；导入策略三选一 |
| E | 数据来源管理页；月度经营简报；筛选默认覆盖区间 |
| F | 演示手册、截图说明、案例文档待你补截图与 PPT |

---

## 2. 主要新增/修改文件

- `docs/v1_3/*`
- `restaurant_analytics/core/adapter_inspect.py`
- `restaurant_analytics/core/mapping_service.py`
- `restaurant_analytics/core/data_validator.py` / `import_service.py`
- `restaurant_analytics/database/schema.sql` / `db_manager.py`
- `restaurant_analytics/views/data_adapter.py` / `data_sources.py` / `monthly_brief.py`
- `restaurant_analytics/views/data_import.py` / `data_quality.py`
- `restaurant_analytics/app.py` / `ui_utils.py`
- `tests/test_v13_adapter_and_quality.py`
- `docs/portfolio/demo_script.md`

---

## 3. 数据架构要点

- L0 `source_files` → L2 `mapping_templates` → L3 业务事实表（增强 sheet/row/batch）  
- `parser_version=v1.3.0`  
- 正式统计仍仅 `status=imported`；阻断 error 默认不可导入  

---

## 4. 测试

运行：`python -m pytest -q`  

新增用例：适配识别、assumption 分级、模板确认约束、替换策略防双计。

---

## 5. 尚未完成 / 限制

- 作品集 PDF/PPT 需你用大纲落地排版与真实截图  
- 适配中心映射结果尚未完全接管 `data_mapper` 硬编码模板（当前：标准三模板仍走原解析；适配中心先解决「识别+确认+存模板」）  
- 平台导出（美团等）仅目录占位，无解析器  
- 同比环比、盈利分析：明确不做  

---

## 6. 启动

- 演示：`run_demo.bat`  
- 真实本地：`run_local.bat` + 适配/导入流程  
