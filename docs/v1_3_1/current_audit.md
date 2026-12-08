# V1.3.1 当前审计（基于实际代码，非仅交付说明）

**审计日期：** 2026-12-08  
**工作区：** `G:\RestaurantBusinessAnalytics`  
**方法：** 阅读核心模块与视图调用链 + 运行 `pytest`

---

## 1. 结论摘要

| 判断 | 说明 |
|------|------|
| V1.3 UI 与表结构大多已落地 | 适配中心、来源页、简报、质量四级、导入策略 UI 存在 |
| **V1.3.1 已打通** | `resolve_parse`：已确认模板 → `mapped_parser`；否则 legacy 三模板；e2e 实测通过 |
| 旧三模板解析 | 仍走硬编码 `data_mapper.py`，可导入 |
| 行级追溯 | 有 `batch_id` + `source_row` + 部分 `source_sheet`；**缺少**原始列名/原始值成对、明细页「查看来源」 |
| 作品集 | 有 md 大纲与演示脚本；**无**已生成 PDF/完整 PNG 截图包可声称交付 |

---

## 2. 功能状态矩阵

| 功能 | UI | 业务接通 | 备注 |
|------|----|----------|------|
| 经营总览/门店/收入/支出 | 有 | **已接通** | 基于 imported 批次聚合 |
| 月度简报 | 有 | **已接通** | 无同比包装 |
| 数据导入（三模板） | 有 | **已接通** | 硬编码 mapper |
| 数据适配中心识别/推荐/保存 | 有 | **已接通** | 确认模板驱动 `mapped_parser` |
| 再次上传自动用模板解析 | 有 | **已接通** | 签名命中已确认模板 |
| 质量分级 assumption | 有 | **已接通** | 日期填充为 assumption |
| 阻断 error 禁入 | 有 | **已接通** | `allow_blocking_errors` |
| 导入策略三选一 | 有 | **已接通** | append/replace/cancel |
| 数据来源管理 | 有 | **目录接通** | 平台为未接入占位，非假 API |
| 明细「查看来源」 | 有 | **已接通** | 缺本地副本则标明不完整 |
| 映射模板版本 | 有 | **已接通** | `version` / `parent_template_id` |
| 演示数据规范文档 | 无独立文件 | — | V1.3.1 需补 |
| 真实试运行指南 | readiness checklist 有 | 缺逐步试点指南 | V1.3.1 需补 |
| 作品集 PDF/截图 | 大纲有 | **未生成实体** | 不可谎称已有 |

---

## 3. 调用链证据

```text
data_import / seed
  → import_service.preview_import / confirm_import
    → data_mapper.parse_workbook   ← 硬编码三模板
    ✗ 不读取 mapping_templates

data_adapter
  → adapter_inspect.inspect_structure
  → mapping_service.save_template / find_template_by_signature
  ✗ 结果不回传 parse_workbook
```

---

## 4. V1.3.1 优先级（本任务）

1. **打通：确认模板 → 映射解析 → 预览 → 质量 → 导入 → 看板**  
2. 明细来源追溯 UI  
3. 分歧列名合成 Excel + 异常 Excel 测试  
4. 演示数据规范 / 真实试点指南 / 作品集文档  
5. 实测报告（必须跑 pytest / 脚本，不写“理论支持”）

---

## 5. 测试基线

审计时点：以工作区 `pytest` 结果为准（V1.3 用例含适配识别与策略；**尚缺**「模板驱动导入」端到端用例）。
