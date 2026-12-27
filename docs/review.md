# 固定版本复核记录

## 2026-12-27 补充核对

当前索引 3,500 条。104 条待复核记录对应 92 个不同内容包，26 条含非文档命中，78 条仅有文档命中。297 处命中的分类计数与上次一致。本轮按索引核对统计，未逐项判断实际行为，保留全部警告。

875 条许可未确认记录中，以下 7 条在技能文档中有许可声明，另 1 条指向缺失文件。下表链接均固定到索引提交。未据此变更许可分类、自动收录规则或归档范围。

| 技能与原文 | 线索 | 仍需确认 |
|---|---|---|
| [langsmith-fetch](https://github.com/ComposioHQ/awesome-claude-skills/blob/be2a406907dbc61b73e6827ded415c96139d13a2/langsmith-fetch/SKILL.md#L484) | 正文标注 MIT | 完整许可文本与版权声明 |
| [vercel-composition-patterns](https://github.com/vercel-labs/agent-skills/blob/18e8440f8e9eebe072fe1617bf19af957e942a97/skills/composition-patterns/SKILL.md#L9) | 元数据标注 MIT | 随附文件的授权范围 |
| [vercel-react-best-practices](https://github.com/vercel-labs/agent-skills/blob/18e8440f8e9eebe072fe1617bf19af957e942a97/skills/react-best-practices/SKILL.md#L4) | 元数据标注 MIT | 随附文件的授权范围 |
| [vercel-react-native-skills](https://github.com/vercel-labs/agent-skills/blob/18e8440f8e9eebe072fe1617bf19af957e942a97/skills/react-native-skills/SKILL.md#L8) | 元数据标注 MIT | 随附文件的授权范围 |
| [vercel-react-view-transitions](https://github.com/vercel-labs/agent-skills/blob/18e8440f8e9eebe072fe1617bf19af957e942a97/skills/react-view-transitions/SKILL.md#L4) | 元数据标注 MIT | 随附文件的授权范围 |
| [vercel-optimize](https://github.com/vercel-labs/agent-skills/blob/18e8440f8e9eebe072fe1617bf19af957e942a97/skills/vercel-optimize/README.md#L89-L91) | 技能 README 标注 MIT | 完整许可文本与版权声明 |
| [twitter-algorithm-optimizer](https://github.com/ComposioHQ/awesome-claude-skills/blob/be2a406907dbc61b73e6827ded415c96139d13a2/twitter-algorithm-optimizer/SKILL.md#L4) | AGPL-3.0，附注提及 Twitter 算法源码 | 声明是否涵盖技能本身 |
| [skill-share](https://github.com/ComposioHQ/awesome-claude-skills/blob/be2a406907dbc61b73e6827ded415c96139d13a2/skill-share/SKILL.md#L4) | 指向 LICENSE.txt | 固定版本的技能目录缺少该文件 |

其余 867 条未找到明确的包级声明：Composio 848 条、Vercel 4 条、Remotion 14 条、Anthropic 1 条。仓库说明、相邻技能或所介绍软件的许可均不足以单独确认这些包的授权。

## 2026-12-26 核验快照

范围为 [目录索引](../catalog/index.json) 中的 3,190 条记录。以下统计对应本次复核，后续同步可能变化。未执行上游技能，未增加归档或修改安装许可。

## 许可线索

原有 988 条未识别记录中，107 条已有许可路径，另有 6 条使用全大写 `LICENSE.TXT`。按索引中的提交读取原始文件，按完整字节计算 SHA-256，仅在内容一致时复用下列线索。`LicenseRef-` 开头的是本项目的说明标签，实际范围以原始条款为准。

| 上游证据 | 条数 | 适用范围 |
|---|---:|---|
| [Trail of Bits](https://github.com/trailofbits/skills/blob/c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5/LICENSE) | 98 | 仓库根目录 CC BY-SA 4.0 |
| [OpenAI 的 Figma 技能](https://github.com/openai/skills/blob/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/figma/LICENSE.txt) | 8 | Figma Developer Terms，含 6 个大写扩展名 |
| [Composio 文档技能](https://github.com/ComposioHQ/awesome-claude-skills/blob/be2a406907dbc61b73e6827ded415c96139d13a2/document-skills/docx/LICENSE.txt) | 4 | docx、pdf、pptx、xlsx 受 Anthropic 相关协议约束 |
| [OpenSkills](https://github.com/numman-ali/openskills/blob/57d933a4f0d5c8659bd8b285f50fb9554360f0b3/LICENSE) | 1 | Apache 2.0 声明 |
| [Sentry Django](https://github.com/getsentry/skills/blob/6bc9c0e69772c3511c424a063e78f396566927dd/skills/django-perf-review/LICENSE) | 1 | 引用仓库根目录 Apache 2.0 条款 |
| [Sentry 安全审查](https://github.com/getsentry/skills/blob/6bc9c0e69772c3511c424a063e78f396566927dd/skills/security-review/LICENSE) | 1 | 仅说明 OWASP 参考资料使用 CC BY-SA 4.0，不能据此推断整包授权 |

其余 875 条在固定提交的技能目录及祖先目录中未找到明确的独立许可文件。Composio 占 851 条，其 [README](https://github.com/ComposioHQ/awesome-claude-skills/blob/be2a406907dbc61b73e6827ded415c96139d13a2/README.md#license) 提到 Apache 2.0，并说明各技能许可可能不同。其余来自 Remotion（14）、Vercel（9）及 Anthropic（1）。Vercel 的 [README](https://github.com/vercel-labs/agent-skills/blob/18e8440f8e9eebe072fe1617bf19af957e942a97/README.md#license) 提到 MIT。保留 `unknown`，待上游确认具体包的授权范围。

## 静态检查

按固定提交读取 181 个不同文件，对照行号重新应用 `registry.rules`。104 条记录的 297 处命中均可复现，其中 244 处位于 Markdown，53 处位于其他文件。分类计数：`remote code` 114、`deletion` 76、`shell pipe` 57、`keys` 36、`override` 14。命中可能出现在示例或警告中，不能用匹配结果判定行为或安全性。

在网页按“待复核”筛选，打开详情即可查看固定版本文件与命中行。人工审核时需结合完整文件、调用路径和依赖判断实际影响。104 条均未归档，继续保留警告并排除在自动收录和安装之外。
