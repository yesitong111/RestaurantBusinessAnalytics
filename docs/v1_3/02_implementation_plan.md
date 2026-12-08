# V1.3 实施计划

**制定日期：** 2026-12-08  
**原则：** 审查已完成 → 按阶段交付 → 复用 V1.2 → 每阶段跑 `pytest` → 不 push、不改未确认口径  

---

## Stage A — 真实业务适配架构设计

交付：
- `docs/v1_3/03_adapter_architecture.md`（数据分层、映射、导入策略、来源中心）
- `docs/v1_3/real_data_readiness_checklist.md`（初稿）
- schema 升级草案（可向后兼容的新表）

退出：架构文档评审通过口径；schema 草案明确，不破坏现有查询。

---

## Stage B — 数据适配中心

交付：
- `core/adapter_inspect.py`：Sheet/表头/样例/公式/合并单元格识别  
- `core/mapping_service.py`：推荐映射、用户确认、模板 CRUD  
- `views/data_adapter.py`：可视化映射 UI  
- 导航入口「数据适配」  
- 映射模板表 `mapping_templates` / `mapping_template_fields`

退出：可对测试台账完成「识别→推荐→确认→保存模板」；不确定字段标记待确认。

---

## Stage C — 数据来源与追溯

交付：
- 新表：`source_files`、可选 `raw_import_cells` 或扩展明细 provenance 字段  
- `import_batches` 增加 `mapping_template_id`, `parser_version`, `import_strategy`  
- 明细保留 `source_row`；问题/适配结果可关联 sheet + 原列名  
- 页面展示「追溯到批次/文件」入口  

退出：任意 imported 明细可回溯到 batch + filename + source_row；旧库可迁移。

---

## Stage D — 数据质量与导入策略

交付：
- severity：`error | warning | info | assumption`  
- 日期前向填充 → `assumption`（不进阻断）  
- 质量页：按级别筛选、建议、确认状态  
- **阻断级 error 默认阻止确认导入**（可强制覆盖需二次确认）  
- 导入策略三选一：追加新期间 / 替换同店同期间 / 取消  
- 导入前后统计核对摘要  

退出：测试台账导入不再出现「几十条严重错误」观感；替换策略有测试。

---

## Stage E — 经营分析优化

交付：
- `views/data_sources.py` 数据来源管理中心  
- `views/monthly_brief.py` 月度经营简报（无同比若无上月）  
- 总览默认日期=覆盖区间  
- 数据完整性/异常轻提示（基于质量汇总）  

退出：新页面可导航；简报仅用已确认指标。

---

## Stage F — 作品集与最终交付

交付：
- 更新 `product_case_study.md`（V1.3 思考链路）  
- `docs/portfolio/demo_script.md`  
- 截图说明 + 尽力采集  
- 升级说明 / 测试报告 / 限制清单  
- 可选 PPT 大纲 markdown（可粘贴到 PPT）  

退出：文档齐全；全量测试绿；无真实数据入库。

---

## 优先级执行顺序

A → B → C → D → E → F  

可并行文档与代码，但 **schema 变更先于依赖它的 UI**。
