# 参考项目核对记录
2026-12-20 从 GitHub codeload 读取快照，以 ZIP 注释固定提交。未执行参考项目。

|项目与版本|源码或文档依据|本地实现与差距|
|---|---|---|
|[SkillsCat](https://github.com/SkillsCat/skillscat/tree/275fbd05c267fbb6cff7911a71cf3cac69c5f0b9) AGPL-3.0|README 的 How We Collect Skills，apps/web/workers/github-events.ts 和 indexing.ts 中来源解析、速率和状态管理|本地分开发现与同步，SQLite 代替云端队列。暂未监听事件或部署索引服务|
|[Vercel Skills](https://github.com/vercel-labs/skills/tree/97dc068369c333513f644050f39315cb745d73d4) MIT|package.json 1.11.0，src/skills/discovery.ts 与 src/agents/installer.ts 的路径、链接和重叠检测|本地仅支持明确指定目录与完整性检查，尚无平台自动适配|
|[VoltAgent](https://github.com/VoltAgent/claude-code-skills/tree/5bf3e6921d9067e6245488203f15d9c342c04844) MIT|README 的目录、质量标准与 CONTRIBUTING.md 的提交规则|分类页自动生成，人工精选与社区审核仍待建设|

独立实现，未移植上述工具代码。仓库是否为工具或导航与是否包含独立技能分别判断。
