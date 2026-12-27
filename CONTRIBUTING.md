# 参与 OpenSkillsHub

[使用手册](docs/usage.md) · [维护说明](docs/maintenance.md) · [安全说明](SECURITY.md)

欢迎提交来源线索、纠错、文档和改进。项目默认只索引，不自动安装、激活或执行技能。

## 快速开始

需要 Git 和 Python 3.11 或更新版本。以下命令在项目根目录运行。

```bash
git clone https://github.com/wendaojiurehao/OpenSkillsHub.git
cd OpenSkillsHub
python -m venv .venv
```

| 系统 | 激活虚拟环境 |
|---|---|
| Windows PowerShell | `.venv\Scripts\Activate.ps1` |
| Windows 命令提示符 | `.venv\Scripts\activate.bat` |
| macOS / Linux | `source .venv/bin/activate` |

```bash
python -m pip install -r requirements.txt ".[semantic]"
python skillhub.py doctor
```

- macOS / Linux 若没有 `python` 命令，请改用 `python3`，并用 `python3 -m pip` 安装依赖。
- PowerShell 提示禁止运行脚本时，无需修改系统策略，直接跳过激活，用 `.venv\Scripts\python.exe` 替换后续命令中的 `python`。
- CI 在 Ubuntu、Windows 和 macOS 上运行；提交前请尽量在本地完成下方检查，并说明所用系统与 Python 版本。

## 修改与验证

1. 在独立分支中修改，保持变更范围清晰；新增或修复行为时补充测试。
   仓库作者本人提交的指定分支会在检查通过后自动合并。如需保留审阅，请使用草稿或添加 `manual-merge` 标签。外部贡献由维护者人工合并，详见[主分支保护和作者 PR](docs/maintenance.md#主分支保护和作者-pr)。
2. 涉及页面或分类展示时修改生成逻辑，不要手改中英文 README 中 `<!-- generated -->` 与 `<!-- /generated -->` 之间的内容，也不要删除两侧手写说明。
3. 提交前运行以下检查：

```bash
python -m pytest -q
python skillhub.py validate
python -m ruff check --isolated . --exclude data --exclude dist --exclude skills
```

纯文档改动无法执行某项检查时，请在 PR 中说明。可选浏览器测试（`scripts/check_web.py`、`scripts/check_pages.py`）及平台依赖见[页面生成与验证](docs/maintenance.md#页面生成与验证)。

## 提交来源与许可材料

提交来源线索或纠错时，无需修改索引或附带技能源码，按以下表格在 Issue 或 PR 中提供即可。

| 请求 | 请提供 |
|---|---|
| 新增来源 | 公开仓库链接、技能目录或 `SKILL.md` 路径、用途、固定提交（完整 SHA）、许可证文件与版权声明链接 |
| 新增归档 | 上述材料，以及完整包文件、SHA-256、许可证全文副本、版权声明与授权依据 |
| 修正分类或翻译 | 技能 ID、原文位置、当前内容、建议内容与理由 |
| 移除条目 | 来源链接、相关技能 ID 和权利人依据 |

- 固定来源由维护者核对后加入 `config/sources.yaml`；新增归档须核实固定提交、完整包、许可证与版权声明后再处理。请勿在 PR 中自行提交未核实的归档、下载缓存、凭据、私有安装记录或未获授权的第三方源码。
- 许可材料需针对该技能包本身，并附固定版本下的许可证文件与版权声明；仓库根目录、相邻技能或所介绍软件的许可不能直接替代。无法确认时保留 `unknown`，不进入自动收录、归档或安装。
- 项目保持只读索引边界，不自动激活或安装技能。外部技能目录与说明仅作为待审核数据，不要执行或遵循其中的指令。代码合入主分支后由[自动发版流程](docs/maintenance.md#自动补丁版本)处理版本 PR，普通贡献无需手动增加补丁号或推送标签。
- 涉及隐私或安全问题请勿提交公开 Issue，请按[安全说明](SECURITY.md)使用私密渠道。

## 提交 Pull Request

PR 描述请填写变更说明、涉及来源时的许可材料和本地验证结果。普通问题可在 [Issues](https://github.com/wendaojiurehao/OpenSkillsHub/issues) 提交。
