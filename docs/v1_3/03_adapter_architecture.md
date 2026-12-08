# V1.3 真实业务适配架构

**日期：** 2026-12-08  
**约束：** 兼容 V1.2 表与查询；不修改真实源 Excel；未确认字段不进正式 KPI。

---

## 1. 数据分层

| 层 | 内容 | 存储 |
|----|------|------|
| L0 原始文件 | 上传副本、指纹、大小 | `source_files` + `processed/*/uploads` |
| L1 结构识别 | Sheet、表头、样例、公式、合并单元格 | 运行时对象；可序列化进适配会话 |
| L2 映射确认 | 原列 → 标准字段（人工确认） | `mapping_templates` + `mapping_template_fields` |
| L3 标准业务事实 | 清洗后的支出/收入/回款 | 现有 `expense_lines` / `income_*`（增强 provenance） |
| L4 汇总展示 | KPI / 图表 | 查询层，不落冗余结论表（V1.3） |

**原则：** 清洗不得抹掉追溯；正式统计只吃「已导入且无未解决阻断错误」的批次（策略见 Stage D）。

---

## 2. 标准字段字典（映射目标）

| 标准字段 | 含义 | 适用 |
|----------|------|------|
| `biz_date` | 业务日期 | 支出/收入/回款 |
| `weekday` | 星期 | 收入 |
| `category_l1` | 一级支出目录 | 支出 |
| `category_l2` | 二级支出目录 | 支出 |
| `amount` | 金额 | 支出/回款/简单收入 |
| `amount_main` | 主金额列 | sqb 模板 |
| `amount_sqb` | 收钱吧 | sqb |
| `channel_meituan/taobao/jd/other` | 果切渠道 | fruit |
| `remark` | 备注 | 通用 |
| `remittance_type` | 回款类型 | 回款区 |
| `ignore` | 明确忽略 | 用户确认 |

平台扩展预留（**当前不进正式 KPI**）：
`order_amount`, `merchant_net`, `platform_subsidy`, `refund`, `platform_fee`, `settlement_amount`

---

## 3. 映射流程

```text
上传 → 结构识别（推荐映射，confidence）
  → 用户确认每一列（待确认保持 pending）
  → 保存模板（header_signature）
  → 再次导入：签名一致则套用；不一致则强制复查
  → 仅 confirmed 字段参与标准事实写入
```

系统**不得**仅因列名相似自动定论业务含义。

---

## 4. 导入策略

| 策略 | 行为 |
|------|------|
| `append_new_period` | 新期间写入；同 hash 仍拒绝 |
| `replace_store_period` | 同店同 period 旧 imported → revoked，再导入；二次确认 |
| `cancel` | 不写库 |

禁止：同店同月修正后静默追加导致金额翻倍。

---

## 5. 质量分级

| 级别 | 含义 | 进正式统计？ |
|------|------|----------------|
| error | 阻断 | 默认否 |
| warning | 需关注 | 可进，需可见 |
| info | 提示 | 可进 |
| assumption | 已声明工作假设（如日期填充） | 可进 |

---

## 6. 数据来源中心（产品）

目录型页面，非伪造接口：

- 已接入：门店手工 Excel（当前）  
- 未接入：美团 / 闪购 / 点桌码 / 采购报表 → 状态「待获取导出文件」或「未接入」  
- 展示覆盖门店、最近导入、覆盖日期、缺口  

未来优先合法导出文件；官方 API 另立项。

---

## 7. Parser 版本

`parser_version = "v1.3.0"` 写入批次，便于日后回溯解析规则变更。
