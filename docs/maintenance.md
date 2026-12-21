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
| 重新下载 | `python skillhub.py sync --all` | 刷新所有快照，仍遵守归档版本锁 |
| 离线重建 | `python skillhub.py build` | 索引、数据库、首页及分类文件 |
| 查看统计 | `python skillhub.py stats` | [最新同步报告](../reports/latest.json) |

候选队列位于 `data/queue.json`，仅用于审核。添加一个公开来源可执行 `python skillhub.py add owner/repo`。批量导入使用 `python skillhub.py import approved.json`，文件内容为已核对的仓库名数组。新加入的本机来源写入 `data/extra.json`，共享来源通过 [配置文件](../config/sources.yaml) 维护。

认证使用环境变量 `GITHUB_TOKEN`。遇到 429 或配额耗尽的 403 时，优先遵守重试或重置时间，单次等待最多 120 秒，最多重试两次。搜索失败时保留页码，不能保证覆盖所有公开仓库。

## 数据与备份

- **稳定标识** 来自仓库名和技能路径。相同文件包按完整内容哈希归组，仍保留不同来源。
- **授权与归档** 许可识别只提供线索。归档固定提交并按 [已核实包哈希](../config/archives.json) 核对。构建过程不重新写入第三方目录。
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
| [代码检查](../.github/workflows/check.yml) | 推送、PR、手动 | 离线测试、索引校验和代码检查 |
| [来源维护](../.github/workflows/sync.yml) | 每日 UTC 01:23、手动 | 发现、同步、报告和补丁，周一与每月首日增加相应报告 |
| [网站部署](../.github/workflows/pages.yml) | main 的网站、索引或构建配置更新 | 校验后发布静态目录 |

### 自动更新与发布

1. 在只读任务中同步已配置来源，生成报告，运行测试、索引校验、代码检查和网站构建。候选搜索不会自动新增来源。可选的 Code Search 限流时，已配置来源仍可更新。
2. [发布前检查](../scripts/check_refresh.py)核对来源完整性、归档清单、统计快照、变更路径和首页手写区。检查失败时停止，诊断信息保存在 `index-preview` 产物中。
3. 仅从 `main` 创建本轮更新 PR。写入任务比对 Git 文件树，合并前再次核对主分支和 PR 提交。版本变化或冲突时停止，不强制合并。其他 PR 不受影响。
4. 自动合并采用 squash。机器人提交不会触发常规推送部署，因此合并成功后单独触发 [Pages](../.github/workflows/pages.yml)。部署失败可从 `main` 手动重跑 Pages。

在仓库 Settings → Secrets and variables → Actions → Variables 设置以下变量。手动运行维护时，默认只读预览，勾选 `propose` 才创建 PR，是否合并仍由第二个开关控制。

| 仓库变量 | 设为 `true` | 设为 `false` 或未设置 |
|---|---|---|
| `AUTO_INDEX_PR` | 定时创建更新 PR | 定时只做预览 |
| `AUTO_INDEX_MERGE` | 自动合并本轮通过检查的 PR 并发布 | 仅创建 PR，等待人工处理 |

本仓库两个开关均启用。旧部署要切换到全自动模式，需启用这两个变量、允许 Actions 创建 PR，并允许 squash 合并。无需迁移索引或安装记录。工作流不绕过分支保护，不审批其他 PR，不修改归档或激活技能。

## 页面生成与验证

中英文首页的两个生成标记之间由程序维护，手写内容放在标记外。分类组名与英文名见 [导航配置](../config/navigation.json)。离线重新生成 Markdown 可执行下面第一条命令。

```bash
python -c "import skillhub as s; s.pages(s.reg.read('catalog/index.json'))"
python -m pytest -q
python skillhub.py validate
python -m ruff check --isolated . --exclude data --exclude dist --exclude skills
python scripts/build_pages.py
```

浏览器测试另外安装 Playwright。Windows 使用 Edge，其他平台使用 Playwright Chromium。执行 `python scripts/check_web.py` 在临时目录验证管理流程。执行 `python scripts/check_pages.py` 检查本地静态包，附加完整站点网址可校验线上版本。
