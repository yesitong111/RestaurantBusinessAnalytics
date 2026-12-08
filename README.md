# 多门店餐饮经营数据分析与可视化系统

**English name:** Multi-Store Restaurant Business Analytics System  
**GitHub repo:** `RestaurantBusinessAnalytics`  
**Version:** V1.0（建设中）

家庭多门店餐饮经营的轻量级 B 端数据分析原型：把已有 Excel 经营报表导入独立系统，完成校验、标准化、汇总与可视化。  
**不替代点餐系统，不修改原共享 Excel，不伪造未取得的平台数据。**

---

## 项目状态（当前阶段）

| 阶段 | 状态 |
|------|------|
| 0. 独立仓库与目录骨架 | ✅ 已完成 |
| 1. 原始 Excel 只读结构分析 | ⏳ 等待你放入 `data/source_copy/` 副本 |
| 2. 字段映射 / 数据字典 / 数据库设计 | 未开始 |
| 3. V1.0 功能与页面设计 | 未开始 |
| 4. 开发与真实数据测试 | 未开始 |

> 在拿到真实 Excel 结构前，不会自行编造业务字段与计算规则。

---

## 技术栈（V1.0）

- Python
- Streamlit（网页界面）
- Pandas（清洗与统计）
- Openpyxl（Excel 检查）
- Plotly（图表）
- SQLite（导入批次与处理后数据）

---

## 目录结构

```text
RestaurantBusinessAnalytics/
├── restaurant_analytics/
│   ├── app.py
│   ├── pages/
│   ├── core/
│   └── database/
├── data/
│   ├── source_copy/     # 你放入的 Excel 副本（不入库）
│   ├── processed/
│   ├── exports/
│   └── demo/            # 脱敏演示数据
├── reports/             # 分析报告、测试记录、作品集材料
├── tests/
├── requirements.txt
├── README.md
└── .gitignore
```

---

## 本地启动（骨架阶段）

```bash
# 建议使用虚拟环境
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# 后续实现 app 后：
# streamlit run restaurant_analytics/app.py
```

当前仓库仅为项目初始化骨架，应用入口将在确认 Excel 结构后实现。

---

## 数据安全

1. 原始 Excel 只读处理，不修改、覆盖、删除源文件。  
2. 真实经营数据、数据库文件默认被 `.gitignore` 排除。  
3. 不向外部 AI 服务自动上传原始经营数据。  
4. 作品集展示前需对门店名与金额脱敏。

---

## Roadmap（非 V1.0）

- 美团 / 闪购 / 点桌码等平台导出文件导入或 API
- PostgreSQL、多用户权限
- 采购库存与成本毛利分析
- AI 经营分析助手

详见后续 `reports/` 中的产品案例说明文档。

---

## 版本管理说明

本仓库与 Unity 项目 `RestaurantVirtualTraining` **完全独立**。  
请用 **GitHub Desktop** 打开本文件夹进行提交与回退：

1. File → Add local repository  
2. 选择：`G:\unity_project\RestaurantBusinessAnalytics`  
3. 已关联远程后，Publish / Push 即可存档

## Naming convention

- All **folder and file names** use English (e.g. `reports/00_stage_status_waiting_for_excel.md`).
- Chinese may appear in **UI text, README content, and report body**, not in path names.
