# Multi-Store Restaurant Business Analytics System

**中文名：** 多门店餐饮经营数据分析与可视化系统  
**GitHub：** [yesitong111/RestaurantBusinessAnalytics](https://github.com/yesitong111/RestaurantBusinessAnalytics)  
**Version：** V1.0 runnable prototype

独立经营台账分析工具：导入 Excel → 校验 → 入库 → 多门店看板。  
**不修改原共享 Excel，不接入未授权平台 API，不伪造无字段支撑的订单/毛利指标。**

---

## Quick start

```powershell
cd G:\RestaurantBusinessAnalytics
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt

# 生成脱敏演示 Excel（可重复执行）
python scripts\generate_demo_data.py

# 启动系统
$env:PYTHONPATH = "G:\RestaurantBusinessAnalytics"
streamlit run restaurant_analytics\app.py
```

打开后可在「经营总览」点击 **一键装载演示数据**，或到「数据导入」选择 `data/demo/` 文件。

---

## Demo vs real data

| Path | Purpose |
|------|---------|
| `data/demo/` | 脱敏合成数据，可提交 Git，用于跑通功能与作品集截图 |
| `data/source_copy/` | 真实家庭经营副本，**只读**，默认 gitignore |
| `data/processed/` | SQLite 与上传副本，默认 gitignore |

已确认：东沙「蒙自源」与「百果蜂」不是同一家店（米线 vs 果切）。演示门店使用虚构名称。

---

## Features (V1)

1. Dashboard：登记收入、支出、回款、工作假设结余、门店对比与趋势  
2. Import：预览 → 检查 → 确认导入；文件指纹防重复  
3. Data quality：异常/缺失/重复/日期填充提示  
4. History：批次列表、撤销、CSV 导出  

---

## Project layout

```text
RestaurantBusinessAnalytics/
├── restaurant_analytics/
│   ├── app.py
│   ├── pages/
│   ├── core/
│   └── database/
├── data/demo/
├── data/source_copy/
├── docs/data_research/
├── scripts/
├── tests/
└── requirements.txt
```

---

## Tests

```powershell
$env:PYTHONPATH = "G:\RestaurantBusinessAnalytics"
python -m pytest -q
```

---

## Roadmap (not in V1)

- 美团 / 闪购 / 点桌码导入或 API
- PostgreSQL、多用户权限
- 采购库存与真实成本毛利
- AI 经营助手

---

## Safety

1. Never modify `data/source_copy/` originals  
2. Real ledgers and SQLite are gitignored  
3. Portfolio screenshots should use `data/demo/` only  
