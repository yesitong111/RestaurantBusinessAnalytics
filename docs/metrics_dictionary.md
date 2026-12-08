# Metrics Dictionary (V1.1)

界面需标明：当前为脱敏演示数据；金额与门店名称为模拟值。

| 指标名称 | 业务含义 | 计算公式 | 数据来源 | 适用门店 | 用户确认 | 工作假设 | 使用限制 |
|----------|----------|----------|----------|----------|----------|----------|----------|
| 登记收入 | 台账左侧日报汇总的经营登记金额 | `SUM(income_daily.amount_registered)` | `income_daily` | 全部已导入门店 | 部分（模板规则按 Excel） | 是（跨模板统一字段名） | 不同收入版式口径未必完全一致，跨业态比较需谨慎 |
| 公司回款 | 台账右侧回款/公司回款金额 | `SUM(income_remittance.amount)` | `income_remittance` | 全部 | 未完全确认 | 是 | **不得**与登记收入合并为“总收入” |
| 支出合计 | 支出明细金额合计 | `SUM(expense_lines.amount)` | `expense_lines` | 全部 | 是（字段存在） | 日期空值前向填充为工作假设 | 采购≠消耗成本 |
| 已导入门店数 | 当前筛选范围内有有效导入数据的门店数 | `COUNT(DISTINCT store_id)` | batches+facts | 全部 | 是 | 否 | 只统计 `status=imported` |
| 一级目录支出 | 自行采购/公司采购/人员支出/运营支出 | `SUM(amount) GROUP BY category_l1` | `expense_lines` | 全部 | 目录取值来自下拉 | 分类业务边界未完全确认 | 不臆造缺失类别 |
| 二级目录支出 | 细项排行 | `SUM(amount) GROUP BY category_l2` | `expense_lines` | 全部 | 否 | 存在别名归一 | 名称不统一时仅作排行参考 |
| 渠道收入（果切模板） | 美团/淘宝/京东/其他 | 各渠道列求和 | `income_daily.channel_*` | 仅 `fruit_channels` | 否 | 是 | 其他模板无此字段时不展示 |
| 收钱吧金额 | 收钱吧列 | `SUM(amount_sqb)` | `income_daily` | 仅 `total_plus_sqb` | 否 | 是（Excel 计入登记收入） | 不得对无该列门店补零伪装 |
| 经营差额（工作假设） | 登记收入−支出合计 | `registered_income - expense_total` | 派生 | 全部 | **否** | **是** | **禁止称为净利润/毛利**；V1.1 主 KPI 默认不展示 |
| 下沙宝龙原结余公式 | `回款-运营-自行-人员` | 原 Excel | 文档保留 | 对应原模板 | 未确认 | — | V1.1 不作为默认看板口径 |
| 订单量/客单价 | — | — | 无字段 | — | — | — | **不计算、不展示假数** |
| 毛利/净利/食材成本 | — | — | 无库存配方损耗 | — | — | — | **不计算** |

## Income template notes

| template_type | amount_registered 规则 |
|---------------|------------------------|
| `fruit_channels` | 美团+淘宝+京东+其他 |
| `simple_total` | 金额列 |
| `total_plus_sqb` | 金额 + 收钱吧 |
