# 参考项目与实现取舍

[维护说明](maintenance.md) · [第三方授权](../THIRD_PARTY_NOTICES.md)

首次核对时间为 2026-12-20。以下链接固定到当时的 GitHub 提交，便于复查。仅阅读公开文档和代码，未运行参考项目。

| 项目 | 核对内容 | OpenSkillsHub 的实现 |
|---|---|---|
| [SkillsCat](https://github.com/SkillsCat/skillscat/tree/275fbd05c267fbb6cff7911a71cf3cac69c5f0b9) · AGPL-3.0 | 公开事件、搜索预算与索引队列 | 轮询事件并保存本地候选，定时工作流生成差异供审核 |
| [Vercel Skills](https://github.com/vercel-labs/skills/tree/97dc068369c333513f644050f39315cb745d73d4) · MIT | 技能识别、目录重叠、安装路径 | 六种目录适配、显式预览、完整性检查和版本恢复 |
| [VoltAgent](https://github.com/VoltAgent/claude-code-skills/tree/5bf3e6921d9067e6245488203f15d9c342c04844) · MIT | 首页导航、质量标准和贡献规则 | 按索引生成双语导航与分类页，区分文档评分和安全状态 |

## 复查入口

- SkillsCat 的 [事件处理](https://github.com/SkillsCat/skillscat/blob/275fbd05c267fbb6cff7911a71cf3cac69c5f0b9/apps/web/workers/github-events.ts) 和 [索引任务](https://github.com/SkillsCat/skillscat/blob/275fbd05c267fbb6cff7911a71cf3cac69c5f0b9/apps/web/workers/indexing.ts)。
- Vercel 的 [技能发现](https://github.com/vercel-labs/skills/blob/97dc068369c333513f644050f39315cb745d73d4/src/skills/discovery.ts) 和 [平台安装](https://github.com/vercel-labs/skills/blob/97dc068369c333513f644050f39315cb745d73d4/src/agents/installer.ts)。
- VoltAgent 的 [贡献指南](https://github.com/VoltAgent/claude-code-skills/blob/5bf3e6921d9067e6245488203f15d9c342c04844/CONTRIBUTING.md)。

上述工具代码未移植到本项目。技能本身的收录和授权分别记录。
