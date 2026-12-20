# 使用与维护
进入项目根目录，激活虚拟环境。下文的命令使用 python skillhub.py，也可以 pip install -e . 后在根目录使用 skillhub。

|命令参数|用途|
|---|---|
|doctor / stats / config|检查环境、报告、种子仓库|
|init|从已有索引重建本地 SQLite FTS5 数据库|
|discover --limit 10|搜索 GitHub topic，候选留在 data/candidates。--resume 继续下一页|
|add owner/repo|下载指定公开仓库，加入本地来源并构建|
|sync|检查各来源 HEAD，变更时下载 ZIP，失败时保留旧缓存|
|build|从本地缓存重建，保留缺少缓存的既有来源|
|search PDF --json|输出匹配记录|
|list --category 学术研究|按准确分类筛选|
|recommend 论文写作|按关键词匹配，排除命中扫描规则的记录|
|info ID / compare ID1 ID2|查看记录与并列对比|
|audit --json|查看可疑命中位置，使用 --limit 控制条数|
|install b6d1a4791d87b89a --dest ./preview --dry-run|预览归档技能，明确审核后去掉 --dry-run 可复制到指定目录|
|installed / uninstall ID --dest ./preview|管理本工具安装且未修改的副本|
|serve|本机网页，JSON 路由 /api/skills|
|mcp|只读 stdio 服务，客户端设置工作目录为项目根目录，使用虚拟环境 Python 和参数 skillhub.py mcp|
|validate / export|校验索引或输出 JSON|

认证可通过环境变量 GITHUB_TOKEN 提供。离线使用无需令牌。备份 config、catalog、skills、reports 与 data/installed。恢复后运行 init 与 validate。缓存默认不进 Git，重新下载可能获得不同提交。禁止并行写同一工作目录。

开发检查使用 python -m pytest -q 和 ruff check --isolated registry.py services.py skillhub.py tests。

## 0.2 使用与迁移

所有命令以项目根目录的 python skillhub.py 为前缀。使用虚拟环境。默认安装 python -m pip install -r requirements.txt。可用 python -m pip install numpy 启用无需联网的低秩语义搜索。

|命令参数|作用|
|---|---|
|semantic 文献检索 --limit 5|对本地双语语料计算 TF-IDF 低秩近似与直接匹配分数。低相关度时检查原文|
|semantic 论文 --model bge-m3|显式调用本机 127.0.0.1:11434 上已配置的 Ollama 模型，向量保存在 data/vectors|
|workflow 金融学毕业论文|根据关键词组合任务步骤，排除命中扫描规则的条目。缺项返回 null，默认不会安装|
|discover --mode code --resume|认证搜索 SKILL.md，要求具备 GitHub Code Search 权限|
|discover --mode events|轮询公开创建和推送事件，按仓库名筛选。事件窗口有限|
|import approved.json|导入审核后的 owner/repo 字符串数组。data/queue.json 是候选队列，先核对来源和下载体积|
|report --period weekly|支持 daily、weekly、monthly。每期同名报告保存当期最新状态|
|observe|更新仓库级热度，同一天只保留一次观测。来源失效时记录错误|
|export --format csv|另支持 jsonl 和 json|
|translate|按英文描述 SHA-256 合并 catalog/zh.json，未命中时保留已有中文简介|
|serve --dest ./data/managed|开启限本机管理。仅在 127.0.0.1 打开，展开已归档条目确认操作。省略 --dest 为只读|

### 安装与升级

以 install b6d1a4791d87b89a --agent codex --dry-run 查看文件、来源、版本与目标目录。只有去掉 --dry-run 才写入。可用 --dest 指定单独目录，或 --agent 选择下表中的适配器。--scope project 默认相对于运行目录，--scope user 相对于用户目录。跨项目安装建议始终显式传 --dest。未运行第三方安装脚本。

|适配器|项目目录|用户目录|
|---|---|---|
|codex、gemini、copilot|.agents/skills|~/.agents/skills|
|claude|.claude/skills|~/.claude/skills 或 CLAUDE_CONFIG_DIR/skills|
|cursor|.cursor/skills|~/.cursor/skills|
|openclaw|.agents/skills|~/.openclaw/skills|

参考 [Codex](https://developers.openai.com/codex/skills/)、[Gemini](https://geminicli.com/docs/cli/skills/)、[Cursor](https://cursor.com/docs/context/skills)、[Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills)。Claude 与 OpenClaw 官网本次返回 403，路径采用 [Vercel 的适配表](https://github.com/vercel-labs/skills/blob/97dc068369c333513f644050f39315cb745d73d4/src/agents/definitions.ts)。目录匹配不代表技能兼容。

安装时 --pin 填写完整提交 SHA。update ID --dest 目录 只接受索引中已审核归档版本，变更锁定版本必须指定新 --pin。rollback ID --dest 目录 恢复上一次备份。uninstall ID --dest 目录 只移除未修改的托管副本。备份保存在目标根目录同级的 .skillhub-backups-* 中，卸载后仍保留。勿并发写入。项目根目录下的 skills 和配置目录不可作为安装目标。

### 数据迁移和翻译

升级前备份 catalog、skills、data/installed 和对应备份目录。旧版托管记录可以继续验哈希，首次更新后开始记录版本历史。运行 init、validate 重建数据库并验证。新增 translation_zh、license_evidence、dependency_files 和 file_count 字段。build 使用原始缓存重算，丢失的来源缓存需 sync。classify、score、deduplicate 均调用同一构建流程。归档来源 obra/superpowers 固定在审核过的提交，其他来源检查 HEAD。

离线翻译在独立 Python 3.12 环境安装 ctranslate2==4.9.4 和 sentencepiece==0.2.3，将 [Argos 英中 1.9](https://argos-net.com/v1/translate-en_zh-1_9.argosmodel) 保存为 data/en.zip，运行 python scripts/translate.py 后在主环境执行 translate。只加载模型数据，不加载外部 Python 代码。机译不可作为安装授权。新增记录不一定已有机译。

### 自动维护

每日 UTC 01:23 抓取候选和来源快照，周一及每月首日额外生成报告。预览保存在 Actions 产物。默认不写远端。可选 PR 作业需要仓库允许 GitHub Actions 创建 PR，并设置 AUTO_INDEX_PR=true 或手动选择 propose。无自动合并。Code Search 缺少权限时会给出警告，候选不会直接进入主索引。MCP 新增 plan_workflow、list_installed_skills、check_skill_updates、get_install_instructions，均为只读。检查更新比较提交号，不保证新版本可安装。

遇到 429 或剩余配额为零的 403 时优先遵守 Retry-After 或重置时间，最多重试两次。单次等待超过 120 秒时结束当前请求，下次从未完成的页继续。

## 首页与分类导航

首页统计与分组取自当前索引。运行 python -c "import skillhub as s; s.pages(s.reg.read('catalog/index.json'))" 可离线刷新。手写内容放在两个 generated 标记之外。新增类别若尚未配置 config/navigation.json，会自动归入其他。此次更新沿用原索引和分类文件路径，无需迁移数据。

## Web 技能管理

在项目根目录运行以下任一命令，再访问 [本机页面](http://127.0.0.1:8765)。

- 浏览目录使用 python skillhub.py serve。按 / 聚焦搜索，按 Esc 关闭弹窗或清除搜索内容。
- 启用管理使用 python skillhub.py serve --dest ./data/managed。进入「本地管理」，打开已归档技能的详情，核对目标目录、版本和文件清单后确认。预览在 90 秒内有效。存在历史备份才显示回滚操作。

横幅统计不同内容包，列表展示每条来源记录。默认排序优先展示一组常见技能，文档分数只评价文档结构。切换卡片、列表、主题或收藏会保存在当前浏览器的本地存储中，换浏览器或端口后不共享。原有索引和安装记录无需迁移。

界面回归测试可用 python scripts/check_web.py。另安装 Python Playwright，Windows 使用 Edge，其他平台使用 Playwright Chromium。检查在临时目录进行，保留真实安装目录不变。

## GitHub Pages 在线目录

访问 [OpenSkillsHub 在线目录](https://wendaojiurehao.github.io/OpenSkillsHub/)，无需安装 Python 或登录。搜索、筛选和收藏都在浏览器中完成。在线版与本机版的收藏按站点分别保存。安装、卸载、升级和回滚仅在本机管理模式中提供。

main 分支的网页资源、catalog/index.json 或部署脚本发生变更时，Pages 工作流会校验索引并自动部署。首次配置需在 GitHub Pages 选择 GitHub Actions。维护预览提交到 PR 后，合并到 main 才会更新线上目录。

本地运行 python scripts/build_pages.py 在 dist/pages 生成只读站点。使用 python scripts/check_pages.py 检查静态构建，也可附加带末尾斜杠的线上网址验证发布。浏览器测试依赖同上。原始索引无需迁移。
