# 收录报告

[最新同步结果](latest.json) · [每日快照](daily/) · [每周快照](weekly/) · [每月快照](monthly/)

| 字段 | 含义 |
|---|---|
| `records` | 全部来源记录数 |
| `unique` | 按完整内容哈希去重后的包数 |
| `archived` | 具有可核对的本地归档的记录数 |
| `review` | 最新同步报告显示数量，周期报告列出待复核的 ID |
| `new` / `updated` | 相对上一次本地构建新增的记录和内容变更 |
| `pending` / `errors` | 缺失或无法处理的来源、路径及异常类型 |

周期报告是对应周期最近一次运行的快照。初次导入的历史记录保存在[第一轮](initial.json)、[第二轮](second.json)与[第三轮](third.json)。

## 自动收录

每轮 `reports/intake.json` 保存 [自动收录](../docs/maintenance.md#自动收录) 的进度和审核结果。旧版本可通过 Git 历史查询。

| 字段 | 含义 |
|---|---|
| `channels` / `cursors` | 搜索渠道结果及下次翻页位置。队列充足时不发起新搜索 |
| `pending` / `retry` / `rotation` | 待审候选、等待重试的候选和已收录来源的复查顺序 |
| `configured` / `reviewed` | 固定来源和自动来源各项审核结果的计数 |
| `admitted` / `skipped` | 本轮通过的版本依据与跳过原因，均以技能 ID 为键 |
| `new` | 本轮首次进入索引的记录数，不含旧版本复查 |

[返回首页](../README.md) · [重新生成报告](../docs/maintenance.md#翻译和报告)
