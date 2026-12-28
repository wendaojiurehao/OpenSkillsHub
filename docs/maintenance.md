# 维护说明

[使用手册](usage.md) · [项目状态](../PROJECT_STATUS.md) · [贡献指南](../CONTRIBUTING.md)

## 索引更新

| 步骤 | 命令 | 产物 |
|---|---|---|
| 查看来源 | `python skillhub.py config` | 种子与本机来源列表 |
| 搜索仓库 | `python skillhub.py discover --resume` | 候选队列、下一页位置 |
| 按文件搜索 | `python skillhub.py discover --mode code` | 搜索公开的 SKILL.md，需要认证 |
| 查看事件 | `python skillhub.py discover --mode events` | 最近公开事件里的候选来源 |
| 增量同步 | `python skillhub.py sync` | 检查上游版本后按需下载 |
| 自动收录 | `python skillhub.py sync --intake --limit 12` | 同步、筛选新技能并更新本地索引和审核报告 |
| 重新下载 | `python skillhub.py sync --all` | 刷新所有快照，仍遵守归档版本锁 |
| 离线重建 | `python skillhub.py build` | 索引、数据库、首页及分类文件 |
| 查看统计 | `python skillhub.py stats` | [最新同步报告](../reports/latest.json) |

`sync` 的任一配置来源同步失败时，查看 `reports/network.json` 并重试。已成功下载的缓存会保留，本轮不会重建索引、数据库或页面，也不会启动自动收录。维护命令不支持 `--dry-run`，传入时直接报错退出。

单独运行 `discover` 只写入本机队列 `data/queue.json`。添加一个公开来源可执行 `python skillhub.py add owner/repo`。批量导入使用 `python skillhub.py import approved.json`，文件内容为已核对的仓库名数组。新加入的本机来源写入 `data/extra.json`，固定来源通过 [配置文件](../config/sources.yaml) 维护。

认证使用环境变量 `GITHUB_TOKEN`。遇到 429 或配额耗尽的 403 时，优先遵守重试或重置时间，单次等待最多 120 秒，最多重试两次。搜索失败时保留页码，不能保证覆盖所有公开仓库。

## 自动收录

每日任务使用 `sync --intake --limit 12`。本地运行同一命令会更新工作区，不会推送。普通 `sync` 不搜索新仓库。

1. **发现** 每轮从队列取最多 12 个新仓库，再轮询复查最多 3 个已有自动来源。队列不足时，通过 GitHub 的 agent-skills 主题、SKILL.md 代码搜索、公开事件补充，保存翻页位置。单个渠道失败会记录异常，其余渠道继续运行。
2. **来源筛选** 只读取名称匹配、公开、未归档、未停用的非派生仓库。GitHub 报告的仓库大小上限为 32,768 KiB，候选 ZIP 下载上限为 32 MB，解压后总量上限为 64 MB，最多 6,000 项和 150 个技能入口。候选只在临时目录中读取。网络异常的候选最多再排队一次。
3. **逐包审核** 检查固定提交、路径、包大小、SKILL.md 元数据、静态风险及目录哈希。自动收录要求描述长度为 12 至 2,000 个字符，文档结构评分至少 20 分，许可文件可识别为 MIT、Apache-2.0、BSD-3-Clause、MPL-2.0、GPL-3.0 或 AGPL-3.0 之一。命中风险、许可不明或重复的包不新增。已配置来源的新包也走此流程。更新未通过时保留上次已收录版本。
4. **发布** 保存通过条目的技能 ID、来源、提交与包哈希，发布前与索引逐项核对。保留既有技能的历史审核状态。自动收录不增加源码归档，也不授予执行权限。

**状态与迁移** 首次运行自动创建 `reports/intake.json`。后续运行从已合并的报告恢复候选队列和复查顺序，不导入本机临时队列。索引增加可选布尔字段 `auto_indexed`，旧记录可直接读取，无需迁移数据库。删除该报告会丢失搜索进度。报告字段见[收录报告](../reports/README.md)。

## 数据与备份

- **稳定标识** 来自仓库名和技能路径。相同文件包按完整内容哈希归组，仍保留不同来源。
- **分类分页** 重建前检查两份 README 的生成标记。分类缩减后，原有自动分页保留返回分类目录的链接，移除过期条目。手写说明请放在 `categories/` 以外。
- **授权与归档** 许可识别只提供线索。归档固定提交并按 [已核实包哈希](../config/archives.json) 核对。构建过程不重新写入第三方目录。
- **许可复核** [固定版本复核记录](review.md)列出已核对的声明、适用范围与待确认来源。`license_evidence.notice_sha256` 是可选字段，仅供比对原始声明，不参与自动准入。旧索引无需迁移，重新采集时自动识别。
- **本机复核记录** `data/reviews/` 按技能 ID 单独保存，首次写入时创建，无需迁移。请单独备份，不要多人并发写入同一条目的记录。更新索引后通过 `review ID` 核对 `current`，对过期结论重新复核。该目录为明文记录，不提供身份认证或防篡改保证。
- **筛选与检索** `catalog_view.py` 维护别名、许可分类和复核顺序。派生字段在读取或生成静态页面时计算，原始索引结构不变。用 `python -m pytest -q tests/test_catalog_view.py` 检查回归用例。
- **搜索性能** `python tests/test_search_performance.py` 在同一索引上对比逐次读取和进程内缓存，检查八个查询的输出是否一致，并报告首次查询和三轮重复查询的耗时。不会修改索引。缓存依据路径与文件元数据失效；若外部文件系统不更新元数据，重启 MCP 进程即可清空缓存。
- **重建数据库** 运行 `python skillhub.py init` 后执行 `python skillhub.py validate`。缺少缓存时保留既有记录。`classify`、`score`、`deduplicate` 走完整构建路径。
- **升级前备份** 保留 `catalog/`、`skills/`、`config/`、`data/installed/` 和对应的隐藏备份目录。旧版无需转换索引。旧备份未记录的版本锁无法推断，必要时请显式指定。

## 翻译和报告

在独立的 Python 3.12 环境安装 `ctranslate2==4.9.4` 和 `sentencepiece==0.2.3`。把 [Argos 英中模型 1.9](https://argos-net.com/v1/translate-en_zh-1_9.argosmodel) 保存为 `data/en.zip`，运行 `python scripts/translate.py`。回到主环境运行 `python skillhub.py translate`，按原文哈希合并译文。技术术语请以原文为准。

```bash
python skillhub.py observe
python skillhub.py report --period daily
python skillhub.py report --period weekly
python skillhub.py report --period monthly
```

观测结果只有在全部来源都成功时才写入快照。任一请求失败会停止生成更新 PR，保留上次完整数据，错误类型和 HTTP 状态可在 Actions 产物或本机 `data/last-observation.json` 查看。

每期报告保存该周期最近一次观测状态。Star、Fork 属于来源仓库，变化值需要至少两次不同日期的有效观测。

## 自动化与发布

| 工作流 | 触发时机 | 行为 |
|---|---|---|
| [代码检查](../.github/workflows/check.yml) | 推送到 `main`、PR、手动 | 离线测试、索引校验和代码检查；未开 PR 的开发分支可手动触发 |
| [来源维护](../.github/workflows/sync.yml) | 每日 UTC 01:23、手动 | 发现、同步、报告和补丁，周一与每月首日增加相应报告 |
| [网站部署](../.github/workflows/pages.yml) | main 的网站、索引或构建配置更新 | 校验后发布静态目录 |
| [自动发版](../.github/workflows/auto-release.yml) | `main` 上的推送检查或手动检查成功 | 判断是否需要版本 PR，校验后合并并触发构建 |
| [构建与发布](../.github/workflows/release.yml) | 自动发版调度或手动 | 测试、构建、隔离安装、校验；手动默认仅预览 |
| [运行机器重试](../.github/workflows/retry-runner.yml) | 代码检查或自动发版失败 | 仅在 macOS 未获分配运行机器时重试 |

### 主分支保护和作者 PR

`main` 要求通过 PR 合入。分支必须与主分支同步，解决全部讨论，并通过 GitHub Actions 的 `test`、`compatibility (windows-latest)` 和 `compatibility (macos-latest)` 三项检查。规则同样适用于管理员，禁止强推和删除。仓库开启 GitHub 原生自动合并，未强制要求审批人数。

原仓库的 [作者 PR 工作流](../.github/workflows/trusted-merge.yml) 只处理仓库作者本人创建并触发检查的同仓库 PR，目标为 `main`，分支前缀为 `feat/`、`fix/`、`perf/`、`refactor/`、`chore/`、`docs/`、`test/`、`ci/`、`hotfix/` 或 `release/`。确认提交、主分支和保护状态后执行 squash 合并，并重新调度主分支检查；网站相关变更另触发 Pages。

如需人工审阅，创建草稿或在检查完成前添加 `manual-merge` 标签。全局暂停作者 PR 自动合并可设置 `PAUSE_OWNER_MERGE=true`。外部贡献、其他分支和检查未通过的 PR 不由此流程合并。版本 PR 与目录同步 PR 分别受各自工作流控制。

### 自动补丁版本

原仓库默认启用，派生仓库不会自动发版。需要允许 GitHub Actions 创建 PR，且分支规则允许机器人合并。如果需要人工审批，流程不会绕过该要求。将仓库变量 `PAUSE_AUTO_RELEASE` 设为 `true` 可暂停后续自动任务；紧急停止时还应取消已运行的发布任务。

1. `main` 通过 Linux、Windows 和 macOS 检查后，与 GitHub 最新正式版标签比较。根目录 Python 模块、`web/`、`pyproject.toml`、`requirements.txt` 或 `scripts/build_pages.py` 发生变动即触发。仅文档、测试、工作流或目录同步不触发。并发合并以最新通过检查的主分支为准，未发布的代码变更会合并到同一版本。
2. 若当前版本与最新正式版相同，机器人将补丁号加一，同步 Python 包、MCP 和更新日志，创建 `auto-release/v版本号-提交` PR。工作流在该分支显式调度 `offline-checks`，跟踪返回的运行 ID 和确切提交。检查通过且 PR 来源、版本、基线和分支均匹配后，机器人执行 squash 合并，再显式调度 `main` 检查。
3. 若主分支版本高于最新正式版（包括手动提升的次版本），跳过递增，按该版本构建。发布任务核对检查运行 ID、提交和分支，验证独立安装、MCP、静态网页和 SHA-256。创建草稿后重新下载并校验三个附件，再公开 GitHub Release 和标签。不会上传至 PyPI。
4. `macos-latest` 是唯一失败项、没有执行任何步骤且 GitHub 明确报告未获取运行机器时，最多自动重试两次。其他失败先查 Actions 日志。修复后可在 `main` 手动运行 `offline-checks` 重新判断，或重跑失败任务。已有同名标签、发布或草稿时停止，请先人工核对，勿覆盖。

本机从包含最新标签的完整仓库运行 `python scripts/auto_release.py v0.6.0` 可预览判断，将参数换成最新正式版标签。默认只读；`--write` 会在需要递增时修改三份版本文件。

### 手动版本发布预览

需要只生成草稿时，先暂停自动发版。手动运行 `release-preview` 时保持 `checked_run` 为空，默认仅上传 `release-files` 构建产物（wheel、源码包和 SHA-256 清单）。在 `main` 通过该提交的推送检查后，勾选 `create_draft` 可创建草稿。`checked_run` 由自动流程填入，提供有效检查 ID 且启用自动发版时会公开发布。

### 安装清单与恢复

批量命令沿用 `data/installed/` 和同级备份目录，不需要转换现有记录。清单格式版本为 1，最大 64 KiB，安装文件哈希含许可副本。确认值用于发现计划变化，不是密码或授权凭证。清单不保存历史备份，请在操作前单独备份托管目录和安装记录。进程异常中断时请先检查 `installed`、目标文件及备份，再恢复匹配的记录和文件。

### 自动更新与发布

1. 在只读任务中同步已配置来源并自动收录候选，生成报告，运行测试、索引校验、代码检查和网站构建。可选的 Code Search 限流时，已配置来源仍可更新。
2. [发布前检查](../scripts/check_refresh.py)核对来源完整性、归档清单、统计快照、变更路径和首页手写区。检查失败时停止，诊断信息保存在 `index-preview` 产物中。
3. 仅从 `main` 创建本轮更新 PR。写入任务比对 Git 文件树，推送 `index-update-*` 分支后再创建 PR。开启自动合并后，`verify` 只读查询本次 PR 的 `check.yml` 检查，锁定运行 ID，逐次核对仓库、工作流、事件、PR 编号、分支和提交。最多等待 55 分钟，容纳 macOS 运行机器分配重试。检查失败、提交变化、冲突或 `manual-merge` 标签都会阻止合并。
4. 自动合并采用 squash。机器人提交不会触发常规推送部署，因此合并成功后单独触发 [Pages](../.github/workflows/pages.yml)。部署失败可从 `main` 手动重跑 Pages。

在仓库 Settings → Secrets and variables → Actions → Variables 设置以下变量。手动运行维护时，默认只读预览，勾选 `propose` 才创建 PR，是否合并仍由第二个开关控制。

| 仓库变量 | 设为 `true` | 设为 `false` 或未设置 |
|---|---|---|
| `AUTO_INDEX_PR` | 定时创建更新 PR | 定时只做预览 |
| `AUTO_INDEX_MERGE` | 自动合并本轮通过检查的 PR 并发布 | 仅创建 PR，等待人工处理 |

无人值守运行还需启用两个变量、允许 squash 合并，并由仓库所有者完成以下一次性配置：

1. [创建细粒度令牌](https://github.com/settings/personal-access-tokens/new?name=OpenSkillsHub-daily-index&pull_requests=write)，限定为当前仓库，授予 `Pull requests: Read and write`，其余保留默认只读元数据。不要授予代码写入、工作流修改或管理权限。设置到期日并在到期前轮换。
2. 在仓库 Settings → Secrets and variables → Actions → **Secrets** 添加 `INDEX_PR_TOKEN`。不要将令牌写进 Variables、仓库、日志或聊天。它只传入创建目录 PR 的步骤。推送分支、读取检查、合并和部署继续使用每个任务独立的 `GITHUB_TOKEN`。
3. 在 `main` 手动运行来源维护，勾选 `propose`。核对 `verify` 日志中的运行链接、三平台检查、合并记录和 Pages 部署。`index-update-*` 不属于作者 PR 自动合并分支，仍由来源维护任务独立核验。

未设置密钥时，回退到 `GITHUB_TOKEN` 建 PR，GitHub 可能要求人工批准该 PR 的工作流；此时在确认来源及改动后选择 **Approve workflows to run**。过期或权限不足的令牌会导致建 PR 失败，更新密钥后重新运行。独立的 `workflow_dispatch` 成功不能代替 PR 的必需检查。参见 [GitHub 的触发规则](https://docs.github.com/en/actions/concepts/security/github_token#when-github_token-triggers-workflow-runs)。旧 PR 应先核对是否已被后续更新取代。无需迁移索引或安装记录。

## 页面生成与验证

中英文首页的两个生成标记之间由程序维护，手写内容放在标记外。分类组名与英文名见 [导航配置](../config/navigation.json)。第一条命令安装验证依赖，第二条离线重新生成 Markdown。

```bash
python -m pip install -r requirements.txt ".[semantic]"
python -c "import skillhub as s; s.pages(s.reg.read('catalog/index.json'))"
python -m pytest -q
python skillhub.py validate
python -m ruff check --isolated . --exclude data --exclude dist --exclude skills
python scripts/build_pages.py
```

浏览器测试运行 `python -m pip install playwright==1.66.1`。Windows 使用 Edge，其他平台运行 `python -m playwright install --with-deps chromium --only-shell`。执行 `python scripts/check_web.py` 在临时目录验证管理流程。执行 `python scripts/check_pages.py` 检查本地静态包，附加完整站点网址可校验线上版本。Pages 工作流上传站点前会自动运行静态包浏览器测试。
