# V1.3.1 测试报告（实测）

**测试日期：** 2026-12-08  
**命令：** `python -m pytest -q`  
**结果：** **16 passed**（以本机最后一次全量运行为准）

---

## 1. 覆盖用例

| 用例集 | 内容 |
|--------|------|
| 既有 V1.1/V1.2 | 演示导入、口径、门店分离、备份恢复、模式隔离 |
| V1.3 | 适配识别、assumption 分级、模板确认约束、替换策略 |
| **V1.3.1** | 分歧列名 Excel 映射导入 + 签名复用；缺字段阻断；旧三模板 `force_legacy` 仍可用 |

## 2. 闭环验证（已自动化）

`tests/test_v131_mapped_import_e2e.py`：

1. 生成分歧列名合成 Excel（此前无模板）  
2. 人工确认字段映射并保存模板（带 version）  
3. `preview_import` 自动命中模板（`parser_mode=mapped_template`）  
4. `confirm_import` 写入 SQLite  
5. `explain_fact_row` 可追溯 batch / sheet / row / 模板  
6. 撤销后替换策略再导入  
7. 缺必要字段样例产生 `mapping_required_missing` 并阻断  
8. 果切 / 简单金额 / 收钱吧三模板 legacy 导入成功  

## 3. 未自动化但仍须人工验收

- 浏览器 UI 各页目视  
- 作品集 PNG 截图采集  
- 真实 `source_copy` 试点（按 pilot guide，本次不自动导入）  

## 4. 已知限制

- 映射驱动解析要求 Sheet 名仍为「支出」「收入」  
- 极端多表头/嵌套区域需继续人工适配  
- 未生成 PDF/视频实体文件  

## 5. 安全抽查

- `data/source_copy` 真实 xlsx 仍 gitignore  
- `*.db` / `processed/**` gitignore  
- 无 git push  
