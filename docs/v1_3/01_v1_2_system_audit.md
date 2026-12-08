# V1.3 前置审查：V1.2 系统现状审计

**审计日期：** 2026-12-08  
**工作区：** `G:\RestaurantBusinessAnalytics`  
**依据：** 当前仓库代码、文档、测试结果与 Git 状态（不以旧审计日期为准）  
**审计结论：** V1.2 可作为 V1.3 基座继续演进；**不要推倒重写**。主要缺口在「非标 Excel 适配」「来源追溯分层」「质量分级噪音」「数据来源中心」与「作品集交付物」。

---

## 0. 环境与仓库快照

| 项 | 实测 |
|----|------|
| Git | `main`，相对 `origin/main` **ahead 1**（`e24d74c`）；工作区另有未提交改动（测试台账/UI/自动装载等） |
| Streamlit | 1.68.0 |
| Pandas | 3.1.2（venv） |
| Plotly | 7.2.0（venv） |
| Openpyxl | 3.1.5 |
| 测试 | **`pytest` 9 passed**（2026-12-08） |
| 演示 Excel | `data/demo/` + `data/test_ledgers/`（6 份脱敏台账） |
| 真实 Excel | `data/source_copy/` 存在，且被 `.gitignore` 忽略（`*.xlsx` + `source_copy/**`） |
| 运行库 | `data/processed/**`、`*.db` 均 gitignore |

### 文档日期问题（需纠正）

| 文档 | 问题 |
|------|------|
| `docs/v1_2/01_current_system_audit.md` | 写「Audit date: **2026-03-08**」，与真实日历不符，属错误旧日期 |
| `docs/data_research/07_confirmed_answers...` | Updated 2026-03-08，同样可疑 |
| `docs/v1_2/04_system_full_overview.md` | 内容较新，未标错误旧日期 |
| 作品集/手册 | 版本写 V1.2，日期未统一 |

**V1.3 约定：** 新文档一律使用真实日期 **2026-12-08**（及后续实际修改日），不沿用 2026-03-08。

---

## 1. 审查项逐条确认

### 1.1 V1.2 页面是否正常

| 页面 | 状态 |
|------|------|
| 经营总览 / 门店 / 收入 / 支出 | 有；演示库预装后可展示 KPI 与图表 |
| 数据导入 / 质量 / 导入历史 / 数据库备份 | 有 |
| 指标口径说明 | 有 |
| 数据适配中心 / 数据来源管理 | **不存在（V1.3 目标）** |
| 月度经营简报 | **不存在（V1.3 评估后可加）** |

导航入口：`restaurant_analytics/app.py` + `views/*`。

### 1.2 测试是否通过

- **是：9 passed**  
- 覆盖：演示导入链路、口径、门店分离、备份恢复、demo/local 模式隔离  

### 1.3 演示 / 本地是否隔离

- **是。** `RBA_DATA_MODE=demo|local` → `data/processed/{mode}/analytics.db`  
- `seed_demo_imports` / `ensure_demo_showcase_data` **仅 demo**；local 禁止自动灌演示数据  
- `run_demo.bat` / `run_local.bat` 分别设置模式  

### 1.4 真实 Excel 是否只读

- **是。** 代码路径不写回 `data/source_copy`；生成脚本只写 `demo` / `test_ledgers` / `samples`  
- 导入使用上传副本或测试样本路径，不修改源共享表  

### 1.5 真实文件 / 库是否 Git 忽略

- **是。** `source_copy/**`、`processed/**`、`*.db`、默认 `*.xlsx`（白名单：demo/samples/test_ledgers）  
- 实测：`百果蜂...xlsx` 被 ignore；`analytics.db` 被 ignore  

### 1.6 导入 / 撤销 / 备份恢复

| 能力 | 状态 |
|------|------|
| 预览→检查→确认导入 | 有 |
| 文件 SHA256 重复拦截 | 有 |
| 同门店同期间替换（checkbox） | 有雏形（`replace_same_period`） |
| 撤销二次确认 + 影响预览 | 有 |
| 备份 / prerestore / 恢复 | 有；测试覆盖同秒文件名冲突修复 |

缺口：内容变化识别弱；导入策略 UX 不够清晰；替换审计可再加强。

### 1.7 数据来源信息是否保留

| 已有 | 缺失 / 薄弱 |
|------|-------------|
| `import_batches`: filename, sha256, stored_path, sheets, period, coverage | 无独立 `source_files` 表 |
| 明细表有 `batch_id`, `source_row` | 无 `source_sheet` 列在业务行上（问题表有 sheet） |
| quality: raw_value | 无 `original_column_name` / `normalized_value` 成对追溯 |
| — | 无 `mapping_template_id` / `parser_version` |
| — | 无「原始导入层 vs 标准层」分离存储 |

**结论：** 批次级追溯够用；**行级完整溯源与映射模板尚不足** → V1.3 升级重点。

### 1.8 指标是否与指标字典一致

对照 `docs/metrics_dictionary.md`：

| 指标 | 一致性 |
|------|--------|
| 登记收入 / 公司回款分列 | 一致 |
| 支出合计 | 一致 |
| 不做净利润/客单价/毛利 | 一致（KPI 未展示） |
| 果切渠道 / 收钱吧条件展示 | 一致 |
| 结余仅工作假设 | 文档有；主 KPI 默认不推 |

---

## 2. V1.2 已实现能力摘要（可复用）

1. 三套收入模板解析（fruit / simple / sqb）  
2. 批次导入、指纹、撤销、操作日志  
3. 质量问题表 + 基础 severity（error/warning/info）  
4. 分析四页 + 备份页 + 口径页  
5. demo/local 隔离 + 测试台账自动装载  
6. UI 组件库与 Plotly 主题  

---

## 3. V1.3 必须补齐的缺口（按优先级）

### P0
1. **数据适配中心**：结构识别 + 人工确认字段映射 + 模板保存  
2. **来源追溯升级**：source_files / mapping_templates / 行级 provenance（不破坏现有表）  
3. **质量分级治理**：增加 Assumption；日期填充不再制造「严重感」；阻断级错误禁止进正式统计  
4. **导入策略显式化**：新增 / 替换期间 / 取消；防同月重复累计  

### P1
5. **数据来源管理中心**（Excel 已有；美团/闪购/点桌码明确「未接入」）  
6. **月度经营简报**（仅基于现有可算指标）  
7. **默认日期落到数据覆盖区间**  
8. **真实数据就绪清单**与安全提醒  

### P2
9. 作品集 PDF/PPT、截图齐全、演示脚本  
10. 指标变化对比（无前期数据则不做同比）  

---

## 4. 风险与约束（执行时必须遵守）

- 不 React 重写；不推翻 V1.2  
- 不擅自改未确认业务口径  
- 不自动 git push；不提交真实经营数据  
- 不伪造平台 API / 登录抓取  
- 订单金额、商家实收、平台优惠、退款、服务费、结算金额必须分列识别（预留，当前无此类正式字段则不进 KPI）  
- 未确认映射字段不进入正式指标  

---

## 5. 审计签字结论

| 问题 | 答案 |
|------|------|
| V1.2 能否作为基座？ | **能** |
| 是否先出计划再改代码？ | **是**（见 `02_implementation_plan.md`） |
| 最大产品缺口？ | **非标 Excel 人工映射适配 + 来源追溯分层** |
| 最大质量噪音？ | **日期填充等 info 计入 issue_count，观感像“一堆错误”** |

下一步：按 Stage A→F 实施，每阶段跑测试。
