# OpenSkillsHub 使用手册

[在线目录](https://wendaojiurehao.github.io/OpenSkillsHub/) · [返回首页](../README.md) · [维护说明](maintenance.md) · [安全说明](../SECURITY.md)

| 你想做什么 | 入口 |
|---|---|
| 浏览、搜索、收藏 | [打开在线目录](https://wendaojiurehao.github.io/OpenSkillsHub/) |
| 离线查找和对比技能 | [本机启动](#本机启动) · [检索与导出](#检索与导出) |
| 管理已安装技能 | [网页管理](#网页管理) · [安装与升级](#安装与升级) |
| 接入 Agent | [只读 MCP](#只读-mcp) |
| 更新索引、生成报告或部署 | [维护说明](maintenance.md) |

## 在线目录更新

每天北京时间 09:23 计划启动同步。系统发现候选仓库，逐包检查新技能，校验目录和统计后按配置创建更新 PR。系统在本次更新分支上直接启动 `offline-checks`，只有对应提交通过检查且满足主分支保护规则时才自动合并并发布 GitHub Pages。超时或检查失败时，PR 留给维护者处理。可在[维护记录](https://github.com/wendaojiurehao/OpenSkillsHub/actions/workflows/sync.yml)查看结果。

网页详情中的“自动筛选通过”表示该版本满足[索引收录规则](maintenance.md#自动收录)。使用前仍需检查原始文件、依赖和许可。自动收录只公开目录信息与固定版本链接，不会安装、激活或执行技能。

## 本机启动

需要 Git 和 Python 3.11 或更新版本。在终端运行以下命令，使用 `python skillhub.py` 时从项目根目录执行。

```bash
git clone https://github.com/wendaojiurehao/OpenSkillsHub.git
cd OpenSkillsHub
python -m venv .venv
```

| 系统 | 激活虚拟环境 |
|---|---|
| Windows PowerShell | `.venv\Scripts\Activate.ps1` |
| macOS / Linux | `source .venv/bin/activate` |

```bash
python -m pip install -r requirements.txt
python skillhub.py doctor
python skillhub.py validate
python skillhub.py serve
```

打开 [127.0.0.1:8765](http://127.0.0.1:8765)，按 `Ctrl+C` 停止服务。若 PowerShell 限制脚本执行，可跳过激活，直接用 `.venv\Scripts\python.exe` 替换命令中的 `python`。也可执行 `python -m pip install -e .`，在项目内用 `skillhub` 代替 `python skillhub.py`。

### 在仓库外使用离线目录

代码变更合入并通过检查后，可从 [GitHub Releases](https://github.com/wendaojiurehao/OpenSkillsHub/releases/latest) 获取最新正式版和 `SHA256SUMS.txt`。纯目录更新不会单独发版，离线快照可能晚于在线目录。已有安装不会自动升级，原有本机安装记录和清单无需迁移。

在项目根目录运行 `python -m pip install .`，然后从任意目录执行 `skillhub doctor`。`catalog` 为 `bundled` 时使用安装时打包的只读索引和网页，支持 `skillhub search PDF`、`skillhub serve`、`skillhub mcp`、比较、推荐、审查和导出。可选的本地语义检索需安装 `".[semantic]"`。安装包不包含技能源码、安装记录或私有缓存。

在仓库根目录运行时，`catalog` 为 `workspace`，优先使用工作区索引。更新仓库后重新执行 `python -m pip install .` 可刷新打包快照。同步、校验、安装管理、`serve --dest` 和使用 Ollama 的向量缓存仍需在仓库内操作。可编辑安装适合仓库内开发。

## 检索与导出

```bash
python skillhub.py search "openai/skills PDF" --limit 5
python skillhub.py list --category "办公自动化"
python skillhub.py info b6d1a4791d87b89a
python skillhub.py compare 1f4830d966ca2e9d 38847bdd80f3c0fe
python skillhub.py recommend "论文写作"
python skillhub.py related b6d1a4791d87b89a --limit 5
python skillhub.py workflow "金融学毕业论文"
python skillhub.py audit --limit 10 --json
python skillhub.py export --format csv
```

- **关键词搜索** 支持中文单字、英文、仓库、分类和技能 ID。空格分隔的词需要全部命中。统一全半角和大小写，斜杠、加号等保留原义。CLI 和 MCP 搜索先匹配再按内容包去重，指定来源或 ID 时可查到同一包的不同记录。
- **中英文别名** 试试 `前端设计 anthropics/skills`、`Ｅｘｃｅｌ表格` 或 `文献综述`。名称和别名优先。网页和 CLI 文本搜索无结果时，对长度 4 到 64 的英文名称提示一次增删、替换或相邻交换的候选；不会自动替换查询。CLI 提示写入标准错误，JSON 输出保持原格式。
- **比较** `compare` 和 MCP 的 `compare_skills` 接受两个不同的有效 ID，按输入顺序返回结果。
- **推荐与组合** 使用已有记录和预设的任务步骤，排除静态检查命中项。空缺步骤返回 `null`。没有自动安装操作。
- **查找相关技能** `related ID` 根据当前索引查找相近技能，默认最多返回 5 条。结果按包去重，排除输入技能的同内容副本和静态检查命中项。无匹配时返回空列表，未知 ID 会报错。加 `--json` 可读取完整记录。此命令也适用于离线安装包，无需下载模型。
- **导出** 支持 `json`、`jsonl`、`csv`，结果写入标准输出。导出保留不同来源的重复记录。

### 许可与静态复核

网页快捷按钮显示当前搜索和其他筛选条件下的记录数。点击同一按钮可以取消该条件。详情页提供固定版本的许可文件和命中行链接。CLI 可组合筛选：

```bash
python skillhub.py list --license-state unknown --limit 10
python skillhub.py audit --priority high --json
python skillhub.py search PDF --license-state standard
python skillhub.py info df40649896f4a853
```

`info`、带许可或优先级筛选的 `list` / `search` JSON、`audit --json` 和 MCP `get_security_report` 可返回 `license_trace`。其中 `url` 指向固定版本的原文行，`needs_confirmation` 列出仍需核实的事项。网页详情可点击“许可线索原文”核对。只有 ID、提交和包哈希均与复核记录相符时才显示；线索不改变许可状态。详见[复核记录](review.md)。

| 筛选参数 | 含义 |
|---|---|
| `--license-state archived` | 已核验归档许可，仍须遵守具体条款 |
| `standard` | 找到标准许可线索，适用范围仍需确认 |
| `custom` | 专门条款、局部声明或未分类的声明 |
| `unknown` | 许可未确认 |
| `--priority high` | 至少一处命中位于文档扩展名以外的文件 |
| `normal` | 仅在 `.md`、`.mdx`、`.rst` 或 `.txt` 中命中 |
| `none` | 无静态命中，可用于 `list`、`search` 和 `recommend` |

优先级只安排复核顺序。文档可能包含实际操作指令，无命中也不代表安全。`audit` 保留全部命中来源，优先列出 `high`。MCP 的 `get_security_report` 提供相同的 `review_priority` 和 `license_state` 字段。

在仓库根目录执行 `python skillhub.py review ID` 查看本机记录。将下方的 `ID`、复核人和理由替换为实际内容后再记录：

```bash
python skillhub.py review ID --decision follow-up --reviewer "复核人" --reason "需核对调用路径"
```

`follow-up` 表示待跟进，`confirmed` 表示确认问题，`false-positive` 表示判断为误报。记录追加到 `data/reviews/`，包含时间、署名、理由、固定来源、提交、包哈希、命中项和许可线索。`current` 仅表示证据与当前索引一致。记录不会改变原有警告、自动准入或安装权限，也不会通过 Web、MCP、导出或安装包公开。命令行可能保留输入历史，请勿写入密钥和隐私信息。

### 可选语义检索

```bash
python -m pip install numpy
python skillhub.py semantic "文献检索" --limit 5
```

默认使用本地双语词频与低秩近似。若已经在本机配置 Ollama，可加 `--model bge-m3`，将查询和索引文本交给本机 11434 端口的模型服务。向量缓存在 `data/vectors/`。

## 网页管理

在线版和本机默认模式只提供浏览功能。要在自己的电脑上管理技能，停止原服务，再运行以下命令。

```bash
python skillhub.py serve --dest ./data/managed
```

1. 访问 [本机管理页](http://127.0.0.1:8765)，确认右上角显示管理模式。
2. 打开 **本地管理**，选择一个已归档技能，查看来源、许可和静态检查记录。
3. 点击安装预览，核对文件清单和目标路径。预览在 90 秒内有效，确认后才会写入。
4. 再次打开详情，可升级或卸载。有历史备份才会显示回滚。

在「本机版本概览」中可按版本一致、版本不同、已锁定或无法比较筛选。详情列出安装时和当前索引中的提交。版本不同只表示提交不一致，无法据此判断新旧或是否可安装。切换已锁定的提交需在命令行显式指定 `--pin`。如果索引中已没有该技能，仍可根据托管记录预览卸载，或从已校验的历史备份回滚。网页不会自动升级。

按 `/` 聚焦搜索。打开详情后，可用 `Tab` 和 `Shift+Tab` 在弹窗内切换焦点，按 `Esc` 关闭详情并返回原卡片。在搜索框中按 `Esc` 清除搜索。收藏、视图和主题保存在当前浏览器中，在线版与本机版各自独立。横幅按内容包去重，卡片列表保留不同来源。

## 安装与升级

> [!IMPORTANT]
> 仅能安装已归档的内容。来源可访问、评分高或静态扫描没有命中，都不能替代人工检查。请先执行预览。

```bash
python skillhub.py install b6d1a4791d87b89a --dest ./data/managed --dry-run
python skillhub.py install b6d1a4791d87b89a --agent codex --dry-run
python skillhub.py installed
```

确认后移除 `--dry-run`。使用 `--dest` 指定目录，或使用 `--agent` 选择下表的平台。默认 `--scope project` 相对于当前项目，`--scope user` 相对于用户主目录。

| 适配器 | 项目级 | 用户级 |
|---|---|---|
| `codex`、`gemini`、`copilot` | `.agents/skills` | `~/.agents/skills` |
| `claude` | `.claude/skills` | `~/.claude/skills` 或 `CLAUDE_CONFIG_DIR/skills` |
| `cursor` | `.cursor/skills` | `~/.cursor/skills` |
| `openclaw` | `.agents/skills` | `~/.openclaw/skills` |

目录依据包括 [Codex](https://developers.openai.com/codex/skills/)、[Gemini](https://geminicli.com/docs/cli/skills/)、[Cursor](https://cursor.com/docs/context/skills) 和 [Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills)。Claude 和 OpenClaw 路径参考 [Vercel 适配表](https://github.com/vercel-labs/skills/blob/97dc068369c333513f644050f39315cb745d73d4/src/agents/definitions.ts)。不同版本或自定义配置可能改变路径。

| 操作 | 参数 | 行为 |
|---|---|---|
| 锁定版本 | `install ID --dest 目录 --pin 完整提交SHA` | 只接受当前可用归档的提交 |
| 升级 | `update ID --dest 目录` | 已锁定时，切换版本须显式指定新的 `--pin` |
| 回滚 | `rollback ID --dest 目录` | 恢复上一份备份及其已保存的版本锁 |
| 卸载 | `uninstall ID --dest 目录` | 仅移除未被修改的托管副本，保留备份 |

以上参数接在 `python skillhub.py` 后，可附加 `--dry-run`。预览和执行结果中的 `pin` 表示操作后的锁定提交，卸载时显示移除前的锁定提交，`null` 表示未锁定。多个平台可能共用同一目录。备份位于目标根目录同级的 `.skillhub-backups-*`，不要并发修改同一目录。

### 批量安装、卸载与清单迁移

仅在完整仓库内使用。以下两条命令分别预览安装和卸载；卸载前目标中必须已有对应的托管副本。

```bash
python skillhub.py batch-install b6d1a4791d87b89a 38847bdd80f3c0fe --dest ./data/managed
python skillhub.py batch-uninstall b6d1a4791d87b89a 38847bdd80f3c0fe --dest ./data/managed
```

1. 指定 1 到 100 个不同的 ID 和一个明确的 `--dest` 目录。批量安装只接受通过原有校验的本地归档。批量卸载只接受未被修改的托管副本。
2. 默认仅返回预览。逐项核对 `plans` 中的路径、版本、文件和许可。在同一条命令末尾加 `--confirm` 和本次输出的完整 `confirm` 值才能写入。`--dry-run` 与 `--confirm` 互斥。目标、顺序、内容或托管记录变化后请重新预览。
3. 批量操作会先检查所有条目。若中途写入失败，会尝试按逆序恢复已完成的条目。卸载备份仍保留。操作期间不要并发修改同一目录，断电或强制结束进程后请核对目录和安装记录。

将指定目录的安装选择和版本锁迁移到另一台机器：

```bash
python skillhub.py export-manifest --dest ./data/managed > ./data/selection.json
python skillhub.py batch-install --manifest ./data/selection.json --dest ./data/restored
```

将 `selection.json` 复制至目标机器后运行第二条命令，再按预览结果确认。清单只含格式版本、技能 ID、提交、安装文件哈希与版本锁，不含目标路径、备份、复核记录或技能源码。安装时要求本机已有内容一致的归档，不会自动下载、覆盖同名目录或升级版本。清单会暴露选用的技能，请按需分享。

## 只读 MCP

在客户端中将工作目录设置为项目根目录，命令为虚拟环境内的 Python 可执行文件，参数为 `["skillhub.py","mcp"]`，使用标准输入输出通信。

同一个 MCP 进程会复用已解析的索引及搜索字段。首次检索需要读取文件，后续查询可复用缓存。通过正常同步替换索引后，下次请求会重新加载。安装记录和本机复核意见不进入搜索缓存。

| 用途 | 工具 |
|---|---|
| 搜索与分类 | `search_skills`、`list_categories`、`get_skill_details` |
| 推荐与比较 | `recommend_skills`、`related_skills`（`query` 传一个 ID，最多 5 条）、`plan_workflow`、`compare_skills` |
| 风险与版本 | `get_security_report`、`list_installed_skills`、`check_skill_updates` |
| 安装预览说明 | `get_install_instructions` |

`get_skill_details` 和 `get_security_report` 的 `query` 支持用空格分隔多个 ID，按输入顺序返回匹配记录，重复 ID 只返回一次。版本比较基于提交号，新的上游提交可能尚无可安装的归档。
