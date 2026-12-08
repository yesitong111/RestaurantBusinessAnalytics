# V1.2 系统全景说明（供验收与改进检查）

**产品：** 多门店餐饮经营数据分析与可视化系统  
**版本：** V1.2  
**技术栈：** Python + Streamlit + Pandas + Plotly + SQLite + Openpyxl  
**推荐启动：** `run_demo.bat`（自动生成测试台账并预装演示库）

> 演示金额为脱敏估算，不代表真实经营结果。真实 Excel 仅作结构参考，位于 `data/source_copy/`（不入库、不自动导入）。

---

## 1. 系统目标与边界

### 目标
把分散的门店月度 Excel 台账，整理进统一本地数据中心，提供：
- 多门店经营总览
- 单店 / 收入 / 支出分析与可视化
- 导入预览、质量检查、批次追溯、备份恢复
- 演示模式（作品集）与本地真实模式（本机试运行）隔离

### 明确不做
- 不把登记收入与公司回款合并
- 不把结余称为净利润
- 无订单数不算客单价；无库存/配方不算真实毛利
- 不自动抓取美团/闪购/点桌码
- 不支持多人实时同时编辑
- 不自动读取 `data/source_copy`

---

## 2. 如何运行（整条链路）

```text
双击 run_demo.bat
  → 设置 RBA_DATA_MODE=demo
  → scripts/generate_demo_data.py  生成脱敏 Excel
  → scripts/prepare_demo_db.py     重建演示 SQLite 并导入 6 份台账
  → streamlit run restaurant_analytics/app.py
  → 浏览器打开页面；侧边栏分组导航进入各模块
```

本地真实模式：`run_local.bat` → `RBA_DATA_MODE=local` → 空库起步，需手动导入。

路径隔离：
| 模式 | 数据库 |
|------|--------|
| demo | `data/processed/demo/analytics.db` |
| local | `data/processed/local/analytics.db` |

---

## 3. 工程结构

```text
RestaurantBusinessAnalytics/
├── run_demo.bat / run_local.bat
├── requirements.txt
├── .streamlit/config.toml          # 主题、隐藏多余工具栏
├── restaurant_analytics/
│   ├── app.py                      # 入口：导航 + 演示自动装载
│   ├── config.py                   # 模式、路径、中文列名、KPI 解释
│   ├── ui_utils.py                 # 统一 UI / 图表组件
│   ├── core/
│   │   ├── excel_reader.py         # 读工作簿
│   │   ├── data_mapper.py          # 识别收入模板、映射字段
│   │   ├── data_cleaner.py         # 日期填充等明确规则
│   │   ├── data_validator.py       # 质量规则
│   │   ├── calculation.py          # 批次指标汇总
│   │   ├── import_service.py       # 预览/确认导入/撤销/演示 seed
│   │   ├── analytics.py            # 看板查询与聚合
│   │   └── backup_service.py       # 备份/恢复
│   ├── database/
│   │   ├── schema.sql
│   │   └── db_manager.py
│   └── views/                      # 各页面
├── data/
│   ├── test_ledgers/               # ★ 功能测试用脱敏 Excel（专用）
│   ├── demo/ / samples/            # 同源镜像，供 seed / 导入页
│   ├── source_copy/                # 真实副本（只读参考，gitignore）
│   └── processed/{demo|local}/     # 运行库、上传、备份、导出
├── scripts/
│   ├── generate_demo_data.py
│   └── prepare_demo_db.py
├── tests/
└── docs/
```

---

## 4. 已实现功能清单（按页面）

### 4.1 经营分析

| 页面 | 功能 |
|------|------|
| **经营总览** | 门店多选 + 日期筛选；KPI：登记收入 / 公司回款 / 支出合计 / 覆盖门店数；每日收入面积趋势；门店收入/支出横向对比；支出一级环形图；收支按日对照柱图；门店汇总表；明细下钻；最新批次；质量提醒；CSV 导出 |
| **门店分析** | 单店选择；登记收入/回款/支出 KPI；收入趋势；支出构成；二级目录排行；果切渠道构成（有则显示）；明细 Tab + 导出；东沙米线与东沙果切独立 |
| **收入分析** | 按日趋势、按月汇总、门店比较、渠道构成（果切模板）、登记收入与回款分列明细 |
| **支出分析** | 一级/二级构成、门店对比、日/月趋势、排序搜索明细；四类一级目录保留；缺失分类不补零 |

### 4.2 数据管理

| 页面 | 功能 |
|------|------|
| **数据导入** | 上传或选练习/测试样本 → Sheet 预览 → 模板识别 → 异常列表 → 勾选确认写入；重复文件指纹拦截 |
| **数据质量** | 缺失、日期、数值、重复、门店、未知分类、公式等问题查看 |
| **导入历史** | 批次元数据；撤销前展示影响范围 + 二次确认 + 操作日志 |
| **数据库备份** | 手动备份、下载、恢复前 prerestore 安全副本、二次确认 |

### 4.3 系统说明
- **指标口径说明**：登记收入 ≠ 回款、不做净利润/客单价/毛利等红线说明

### 4.4 横切能力
- 演示/本地模式隔离
- 统一 UI 组件与 Plotly 主题
- 中文表头映射
- pytest：导入链路、口径、门店分离、备份恢复、模式隔离（当前 9 passed）

---

## 5. UI 设计说明

### 设计方向
现代轻量 B 端经营分析（偏 Airtable / 干净数据分析后台），电脑端优先。

### 视觉规范（实现于 `ui_utils.py` + `.streamlit/config.toml`）
| 项 | 现状 |
|----|------|
| 主色 | `#0F766E` 青绿 |
| 辅色 | `#2563EB` / `#D97706` |
| 背景 | 浅灰渐变 `#EEF2F6 → #F3F5F8` |
| 卡片 | 白底、细边框、16px 圆角 |
| 字体 | IBM Plex Sans + Noto Sans SC |
| 导航 | Streamlit `st.navigation` 侧边分组 |
| 模式条 | 演示橙底提示 / 本地蓝底提示 |
| 图表 | 面积趋势、横向条形、环形图、分组柱；统一 colorway |
| 干扰项 | 隐藏 Deploy / 主菜单等 Streamlit 默认工具 |

### 共享组件
KPI 卡、页头、筛选条、空状态、导入引导、meta chip、质量标签、可搜索表格、导出按钮、图表工厂函数。

---

## 6. 数据如何跑（端到端）

```text
Excel（支出/收入/汇总）
  → excel_reader 读取
  → data_mapper 识别收入模板并解析行
       fruit_channels | simple_total | total_plus_sqb
  → data_cleaner（如支出日期前向填充）
  → data_validator 产出 quality_issues
  → 用户确认（或演示 seed）
  → SQLite：
       import_batches + expense_lines + income_daily + income_remittance + quality_issues
  → analytics 仅聚合 status='imported' 批次
  → views + Plotly 展示
```

### 关键计算口径
| 指标 | 规则 |
|------|------|
| 登记收入 | 按模板：渠道合计 / 金额列 / 金额+收钱吧 |
| 公司回款 | 收入表右侧回款区，单独表 `income_remittance` |
| 支出合计 | `expense_lines.amount` 之和 |
| 结余（工作假设） | 仅说明用：登记收入 − 支出；**不叫净利润** |
| 门店身份 | `品牌 + 店名`；同地址不同品牌不合并 |

---

## 7. SQLite 数据结构（7 张业务表）

| 表名 | 作用 | 主要字段 |
|------|------|----------|
| `stores` | 门店主数据 | store_code, brand_name, store_name, business_type |
| `import_batches` | 导入批次 | filename, sha256, period, coverage, row_count, issue_count, status |
| `expense_lines` | 支出明细 | biz_date, category_l1/l2, amount, remark, batch/store |
| `income_daily` | 日报收入 | biz_date, template_type, 渠道/金额/收钱吧, amount_registered |
| `income_remittance` | 公司回款 | biz_date, remittance_type, amount |
| `quality_issues` | 质量问题 | severity, issue_code, message, sheet/row |
| `operation_logs` | 操作留痕 | action, detail, batch_id |

当前演示库规模（预装后约）：
- 门店 4
- 导入批次 6
- 收入日行约 182
- 支出行约 517

---

## 8. 脱敏测试 Excel 详细说明

**目录：** `data/test_ledgers/`  
**文件数：** 6 个 `.xlsx`  
**每个文件固定 3 个 Sheet：** `支出` / `收入` / `汇总`

### 8.1 文件清单

| # | 文件名 | 门店 | 期间 | 收入模板 |
|---|--------|------|------|----------|
| 1 | 测试_果切东沙_2026年11月.xlsx | 鲜切果坊·东沙店 | 2026-11 | fruit_channels |
| 2 | 测试_米线下沙_2026年10月.xlsx | 云起米线·下沙店 | 2026-10 | simple_total |
| 3 | 测试_米线下沙_2026年11月.xlsx | 云起米线·下沙店 | 2026-11 | simple_total |
| 4 | 测试_米线东沙_2026年11月.xlsx | 云起米线·东沙店 | 2026-11 | total_plus_sqb |
| 5 | 测试_米线金座_2026年10月.xlsx | 云起米线·金座店 | 2026-10 | total_plus_sqb |
| 6 | 测试_米线金座_2026年11月.xlsx | 云起米线·金座店 | 2026-11 | total_plus_sqb |

### 8.2 Sheet「支出」（所有文件相同列结构）

| 列 | 含义 |
|----|------|
| 日期 | 业务日；同日多行可只在首行写日期 |
| 一级目录 | 自行采购 / 公司采购 / 人员支出 / 运营支出 |
| 二级目录 | 如买菜平台、集中订货、小时工、电费、推广费、店铺租金等（脱敏名） |
| 金额 | 支出金额 |
| 备注 | 可选 |

另有：`D1 = SUBTOTAL(9, …)` 模拟台账合计公式。

### 8.3 Sheet「收入」——三种版式

**A. 果切渠道版（测试_果切东沙）**
| 左侧日报 | 右侧回款区 |
|----------|------------|
| 日期、星期、美团、淘宝、京东、其他、金额(=SUM渠道)、备注 | 日期、类型、金额、备注 |

**B. 简单金额版（测试_米线下沙）**
| 左侧日报 | 右侧公司回款 |
|----------|--------------|
| 日期、星期、金额、备注 | 日期、星期、金额、备注 |

**C. 金额+收钱吧版（测试_米线东沙 / 金座）**
| 左侧日报 | 右侧公司回款 |
|----------|--------------|
| 日期、星期、金额、收钱吧、备注 | 日期、星期、金额、备注 |

登记收入工作假设：C 类为 `金额 + 收钱吧`。

### 8.4 Sheet「汇总」

| 内容 | 说明 |
|------|------|
| 四类支出汇总公式 | SUMIFS 指向支出表 |
| 登记收入 / 公司回款 | 引用收入表合计格 |
| 当月结余 | `登记收入 − 四类支出`（标注工作假设，非审计净利润） |

### 8.5 当前演示库门店汇总（脱敏金额，供对照）

| 门店 | 业态 | 模板 | 登记收入 | 公司回款 | 支出合计 |
|------|------|------|----------|----------|----------|
| 云起米线·下沙店 | 米线 | simple_total | ≈16.7万 | ≈6.7万 | ≈7.3万 |
| 云起米线·东沙店 | 米线 | total_plus_sqb | ≈6.5万 | ≈2.9万 | ≈2.5万 |
| 云起米线·金座店 | 米线 | total_plus_sqb | ≈27.5万 | ≈10.0万 | ≈9.2万 |
| 鲜切果坊·东沙店 | 果切 | fruit_channels | ≈1.8万 | ≈0.7万 | ≈2.2万 |

量级参考真实台账结构后扰动生成；周末略抬收入；含租金、水电、集中订货、日常买菜、小时工、推广等常见餐饮支出形态。

---

## 9. 实现方法小结（怎么做出来的）

1. **只读研究**真实 Excel 版式与公式关系 → 写入 `docs/data_research/`  
2. **确认业务红线**（东沙两店不合并、收入/回款分列等）  
3. **SQLite schema** 按「批次 + 明细」建模，保证可撤销、可追溯  
4. **解析三套收入模板**，避免强行统一口径  
5. **Streamlit 分组导航**做 B 端信息架构  
6. **ui_utils** 抽公共组件，统一图表与空状态  
7. **demo/local 双库** + bat 启动脚本  
8. **test_ledgers** 专用脱敏台账 + 启动自动 seed，保证一打开就能看全模块  

---

## 10. 建议改进与优化清单（供你检查）

### P0（建议优先）
1. **质量问题数量偏多**：当前测试批次 `issue_count` 可达几十条（多为日期填充/公式类提示）。应区分「可接受工作提示」与「真正异常」，避免质量页噪音过大。  
2. **果切店支出略高于登记收入**：虽可能真实发生，但作品展示上可微调支出构成，避免评审误解为模型错误。  
3. **日期筛选默认空白**：新用户不知道应选 2026-10～2026-11；建议默认填入数据覆盖区间。  
4. **作品集整页截图仍缺**：`docs/portfolio/screenshots/` 需补齐 01–07 PNG。

### P1
5. UI 仍受 Streamlit 控件限制（筛选器样式、表格视觉）；可继续加强 section panel / 图表标题层级。  
6. 导入页门店猜测可更稳（按文件名映射测试表）。  
7. 增加「一键导出本月经营简报 PDF/Excel」。  
8. 质量页按严重级别筛选与「仅看 error」。  
9. 本地模式首次引导向导（三步导入）。

### P2（真实投用前）
10. 用户登录与权限（店长只能看本店）  
11. PostgreSQL / 局域网部署  
12. 更强的 Excel 版式自适应  
13. 库存与毛利（需新数据源）  
14. 平台账单对接  

### 已做得较好、可保持
- 口径诚实、红线清晰  
- 批次指纹防重复、撤销二次确认  
- 演示/真实隔离与备份恢复  
- 三模板并存、门店业态独立  
- 自动装载测试台账，利于演示  

---

## 11. 验收自检清单

- [ ] `run_demo.bat` 打开后总览有 KPI 与图表  
- [ ] 门店分析可切换果切东沙 / 米线东沙且数据不同  
- [ ] 收入页登记收入与回款分列  
- [ ] 支出页四类目录可见且无数据类不造假  
- [ ] 导入历史有 6 个批次  
- [ ] 数据质量可打开明细  
- [ ] 备份页可创建/下载  
- [ ] `pytest` 全绿  
- [ ] 未把 `source_copy` / 真实 db 提交 Git  

---

*本文档路径：`docs/v1_2/04_system_full_overview.md`*
