# Multi-Store Restaurant Business Analytics System

**中文名：** 多门店餐饮经营数据分析与可视化系统  
**Version：** V1.2  
**GitHub：** https://github.com/yesitong111/RestaurantBusinessAnalytics

将多门店分散 Excel 台账整理到统一数据中心，提供经营总览、门店/收入/支出分析、数据质量管理、批次追溯与数据库备份。  
**不修改原共享 Excel；演示环境使用脱敏数据；不计算无字段支撑的净利润/毛利/客单价。**

---

## Quick start（Windows）

### 演示模式（默认，作品集 / 功能体验）

1. 安装依赖（首次）：

```powershell
cd G:\RestaurantBusinessAnalytics
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python scripts\generate_demo_data.py
```

2. 双击 `run_demo.bat`，或：

```powershell
$env:PYTHONPATH = "G:\RestaurantBusinessAnalytics"
$env:RBA_DATA_MODE = "demo"
streamlit run restaurant_analytics\app.py
```

打开后可在「经营总览」装载演示数据。界面会标明：**演示模式（脱敏数据）**。

### 本地真实数据模式（仅本机）

双击 `run_local.bat`。

- 数据写入 `data/processed/local/`，与演示库隔离  
- **不会**自动读取或导入 `data/source_copy/`  
- 必须手动上传 → 预览 → 检查 → 确认导入  
- 真实库与备份默认不进入 Git  

---

## Navigation（V1.2）

**经营分析**
1. 经营总览  
2. 门店分析  
3. 收入分析  
4. 支出分析  

**数据管理**
5. 数据导入  
6. 数据质量  
7. 导入历史  
8. 数据库备份  

**系统说明**
9. 指标口径说明  

---

## Demo vs local

| 模式 | 启动 | 数据库 | 用途 |
|------|------|--------|------|
| demo | `run_demo.bat` | `data/processed/demo/` | 脱敏展示 |
| local | `run_local.bat` | `data/processed/local/` | 真实台账本机试运行 |

| Path | Purpose |
|------|---------|
| `data/demo/` | 脱敏合成数据（可入库） |
| `data/source_copy/` | 真实副本只读，gitignore |
| `data/processed/` | 运行库 / 上传 / 备份 / 导出，gitignore |

已确认：东沙米线门店与东沙果切门店不是同一家店。

---

## Metrics policy

详见 `docs/metrics_dictionary.md` 与 `docs/calculation_rules_v1.md`。

- 登记收入 ≠ 公司回款（分列）  
- 不把收入−支出称为净利润  
- 不同收入模板不可默认同口径  
- 采购金额 ≠ 食材消耗成本  

---

## Tests

```powershell
$env:PYTHONPATH = "G:\RestaurantBusinessAnalytics"
python -m pytest -q
```

---

## Docs

| 文档 | 路径 |
|------|------|
| 用户手册 | `docs/user_guide.md` |
| 技术说明 | `docs/technical_documentation.md` |
| 产品案例 | `docs/portfolio/product_case_study.md` |
| UI 规范 | `docs/v1_2/ui_design_system.md` |
| 真实数据接入计划 | `docs/v1_2/real_data_onboarding_plan.md` |
| 截图说明 | `docs/portfolio/screenshots/README.md` |

---

## Roadmap（不在 V1.2）

- 美团 / 闪购 / 点桌码导入或 API  
- PostgreSQL、登录与权限  
- 库存配方与真实毛利  
- 多人实时协同编辑  
- AI 经营助手  
