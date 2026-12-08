# Multi-Store Restaurant Business Analytics System

**中文名：** 多门店餐饮经营数据分析与可视化系统  
**Version：** V1.1  
**GitHub：** https://github.com/yesitong111/RestaurantBusinessAnalytics

将多门店分散 Excel 台账整理到统一数据中心，提供经营总览、门店/收入/支出分析与数据质量管理。  
**不修改原共享 Excel；演示环境使用脱敏数据；不计算无字段支撑的净利润/毛利/客单价。**

---

## Quick start

```powershell
cd G:\RestaurantBusinessAnalytics
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt

python scripts\generate_demo_data.py

$env:PYTHONPATH = "G:\RestaurantBusinessAnalytics"
streamlit run restaurant_analytics\app.py
```

打开后可在「经营总览」装载演示数据。

---

## Navigation (V1.1)

**经营分析**
1. 经营总览
2. 门店分析
3. 收入分析
4. 支出分析

**数据管理**
5. 数据导入
6. 数据质量
7. 导入历史

**系统说明**
8. 指标口径说明

---

## Demo vs real data

| Path | Purpose |
|------|---------|
| `data/demo/` | 脱敏合成数据（可入库 Git） |
| `data/source_copy/` | 真实副本只读，默认 gitignore |
| `data/processed/` | SQLite / 上传副本，默认 gitignore |

界面顶部会显示：**当前为脱敏演示数据**。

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

## Portfolio

作品集说明见 `docs/portfolio/`。

---

## Roadmap (not in V1.1)

- 美团 / 闪购 / 点桌码导入或 API
- PostgreSQL、权限体系
- 库存配方与真实毛利
- AI 经营助手
