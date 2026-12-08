# 技术说明文档

**产品：** 多门店餐饮经营数据分析与可视化系统  
**版本：** V1.2  
**架构：** Python + Streamlit + Pandas + Plotly + SQLite

---

## 1. 技术架构

```text
Excel (.xlsx)
    → excel_reader / data_mapper / data_cleaner / data_validator
    → import_service（批次、指纹、撤销）
    → SQLite（按模式隔离）
    → analytics / calculation
    → Streamlit views + ui_utils（KPI/图表/表格）
```

| 层级 | 职责 |
|------|------|
| `restaurant_analytics/app.py` | 入口、分组导航、模式角标 |
| `config.py` | `RBA_DATA_MODE`、路径、中文列名、KPI 帮助文案 |
| `ui_utils.py` | 统一 UI 组件与 Plotly 样式 |
| `core/` | 导入、校验、计算、分析、备份 |
| `database/` | schema、连接、CRUD |
| `views/` | 各业务页面 |
| `data/demo/` | 脱敏演示 Excel（可入库） |
| `data/processed/{demo\|local}/` | 运行库、上传副本、备份、导出（默认 gitignore） |
| `data/source_copy/` | 真实副本只读，永不入库 |

---

## 2. 数据模式隔离

环境变量：`RBA_DATA_MODE=demo|local`（默认 `demo`）

| 模式 | 数据库 | 说明 |
|------|--------|------|
| demo | `data/processed/demo/analytics.db` | 作品集/演示；可装载脱敏数据 |
| local | `data/processed/local/analytics.db` | 真实试运行；禁止自动 seed 演示数据 |

启动脚本：

- `run_demo.bat` → demo  
- `run_local.bat` → local  

真实模式**不会**自动扫描或导入 `data/source_copy`。

---

## 3. 数据库结构（要点）

主要表（详见 `restaurant_analytics/database/schema.sql`）：

- `stores` — 门店主数据（业态独立）  
- `import_batches` — 批次、文件指纹、覆盖日期、状态  
- `income_daily` / `expense_lines` — 明细（关联 batch）  
- `data_issues` — 质量问题  
- `operation_logs` — 备份/恢复/撤销等操作留痕  

看板与统计仅使用 `status='imported'` 的批次。

---

## 4. 数据处理流程

1. 上传文件到当前模式 `uploads/`  
2. 解析 Sheet，识别收入模板类型  
3. 映射中文字段 → 标准字段  
4. 清洗（日期填充等明确规则）  
5. 校验（缺失、日期、数值、重复、门店、分类、公式）  
6. 用户确认后写入；记录 SHA256  
7. 重复指纹拒绝再次导入  
8. 可撤销批次并写操作日志  

业务红线：

- 登记收入 ≠ 公司回款  
- 不把结余称为净利润  
- 无支撑字段不算客单价/毛利  
- 采购金额 ≠ 食材消耗成本  

---

## 5. 模块职责

| 模块 | 说明 |
|------|------|
| `excel_reader` | 读取工作簿/Sheet |
| `data_mapper` | 模板识别与字段映射 |
| `data_cleaner` | 规范化 |
| `data_validator` | 质量规则 |
| `import_service` | 预览、确认导入、撤销、演示 seed |
| `calculation` / `analytics` | 指标聚合 |
| `backup_service` | 备份与恢复（微秒级文件名；恢复前 `prerestore` 安全副本） |
| `ui_utils` | KPI、空状态、筛选、图表主题、导出按钮 |

---

## 6. 安装依赖

```powershell
cd G:\RestaurantBusinessAnalytics
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

主要依赖：Streamlit、Pandas、Plotly、Openpyxl、pytest。

---

## 7. 启动

```powershell
# 演示
run_demo.bat

# 或
$env:PYTHONPATH = "G:\RestaurantBusinessAnalytics"
$env:RBA_DATA_MODE = "demo"
streamlit run restaurant_analytics\app.py
```

首次演示可在「经营总览」装载演示数据，或运行：

```powershell
python scripts\generate_demo_data.py
python scripts\smoke_seed.py
```

---

## 8. 测试

```powershell
$env:PYTHONPATH = "G:\RestaurantBusinessAnalytics"
python -m pytest -q
```

覆盖：演示导入链路、口径核对、门店分离、备份恢复、模式隔离。

---

## 9. 升级建议（V1.2 → 后续）

1. 拉取代码后 `pip install -r requirements.txt`  
2. 备份当前 `data/processed/*/analytics.db`  
3. 用对应模式启动验证页面与导入历史  
4. 若 schema 有变更，优先在新库验证后再恢复数据  

不要把真实 Excel / 真实数据库 push 到远程。

---

## 10. 数据安全注意事项

1. `.gitignore` 已排除 `data/source_copy/**`、`data/processed/**`、`*.db`、多数 Excel  
2. 备份下载后请存放在本机安全位置  
3. 演示与真实路径分离，避免混库  
4. 恢复操作需二次确认，并自动保留 prerestore 副本  
5. 当前版本无多用户登录与权限；多人并发请另做 PostgreSQL + 鉴权方案  
6. 不宣称平台 API、实时协同编辑等未实现能力  

---

## 11. UI 设计规范

见 `docs/v1_2/ui_design_system.md`。共享组件集中在 `restaurant_analytics/ui_utils.py`。
