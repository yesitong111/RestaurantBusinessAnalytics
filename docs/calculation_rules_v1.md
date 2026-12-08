# V1 Calculation Rules

## Confirmed business facts

- 蒙自源东沙 ≠ 百果蜂东沙（不同门店）
- 蒙自源 = 米线；百果蜂 = 果切

## Metrics available in V1

| Metric | Formula | Source |
|--------|---------|--------|
| 支出合计 | SUM(expense.amount) | 支出明细 |
| 登记收入 | SUM(income.amount_registered) | 收入日明细 |
| 公司回款 | SUM(remittance.amount) | 收入回款区 |
| 结余(工作假设) | 登记收入 − 支出合计 | 派生指标 |

## Income `amount_registered` by template

| Template | Rule |
|----------|------|
| fruit_channels | 美团+淘宝+京东+其他（与 Excel `SUM(C:F)` 一致） |
| simple_total | 金额列 |
| total_plus_sqb | 金额 + 收钱吧（与 Excel `SUM(C,D)` 一致） |

## Explicitly NOT calculated in V1

- 订单量 / 客单价
- 毛利 / 净利 / 食材消耗成本
- Excel 下沙宝龙原结余公式 `回款-运营-自行-人员`（仅文档保留，默认不作为看板唯一口径）
