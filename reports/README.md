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

[返回首页](../README.md) · [重新生成报告](../docs/maintenance.md#翻译和报告)
