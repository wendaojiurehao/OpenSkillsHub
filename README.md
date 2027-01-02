<p align="center">
  <img src="docs/assets/openskillshub.svg" width="100%" alt="OpenSkillsHub · 开源技能目录">
</p>

<p align="center">
  <a href="https://wendaojiurehao.github.io/OpenSkillsHub/"><b>打开在线目录 ↗</b></a>　·　
  <a href="docs/usage.md">使用手册</a>　·　
  <a href="rankings/documentation.md">文档评分</a>　·　
  <a href="reports/README.md">收录报告</a>
</p>

<p align="center">
  <a href="https://github.com/wendaojiurehao/OpenSkillsHub/actions/workflows/check.yml"><img src="https://github.com/wendaojiurehao/OpenSkillsHub/actions/workflows/check.yml/badge.svg?branch=main" alt="CI"></a>
  <a href="https://github.com/wendaojiurehao/OpenSkillsHub/actions/workflows/sync.yml"><img src="https://github.com/wendaojiurehao/OpenSkillsHub/actions/workflows/sync.yml/badge.svg" alt="Index maintenance"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%2B-316e98?logo=python&amp;logoColor=white" alt="Python 3.11+"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-147d6d" alt="MIT"></a>
</p>

<p align="center">
  <b>简体中文</b> · <a href="README_EN.md">English</a>
</p>

**按任务找技能，按版本查来源。** 在线目录无需登录。下载仓库后，可以离线检索、对比技能，并预览已归档技能的安装路径。

[分类导航](#分类导航) · [快速开始](#快速开始) · [最近收录](rankings/newest.md) · [来源热度](rankings/repositories.md) · [参与贡献](CONTRIBUTING.md)

<details>
<summary>查看 Web 管理界面</summary>

![OpenSkillsHub Web UI](docs/assets/web-ui.png)

[手机端深色主题](docs/assets/web-mobile.png)

</details>

<!-- generated -->

<p align="center"><b>3,667</b>&nbsp;来源记录 &nbsp; · &nbsp; <b>3,601</b>&nbsp;去重技能包 &nbsp; · &nbsp; <b>103</b>&nbsp;来源仓库 &nbsp; · &nbsp; <b>28</b>&nbsp;收录分类 &nbsp; · &nbsp; <b>8</b>&nbsp;本地归档</p>

## 分类导航

| 领域 | 分类与技能包数量 |
|---|---|
| **开发与运维** | [编程](categories/23-1.md)&nbsp;482 · [前端](categories/7-1.md)&nbsp;60 · [后端](categories/22-1.md)&nbsp;10 · [测试](categories/6-1.md)&nbsp;135 · [云与运维](categories/10-1.md)&nbsp;255 · [信息安全](categories/11-1.md)&nbsp;121 |
| **智能体与工具** | [智能体](categories/19-1.md)&nbsp;104 · [技能开发](categories/15-1.md)&nbsp;34 · [MCP与集成](categories/16-1.md)&nbsp;893 · [机器学习](categories/17-1.md)&nbsp;33 · [自动化浏览](categories/13-1.md)&nbsp;8 |
| **研究与数据** | [研究工具](categories/4-1.md)&nbsp;165 · [论文写作](categories/1-1.md)&nbsp;9 · [数据分析](categories/5-1.md)&nbsp;8 · [数据库](categories/18-1.md)&nbsp;17 · [量化金融](categories/2-1.md)&nbsp;3 · [自然科学](categories/27-1.md)&nbsp;11 |
| **办公与协作** | [办公自动化](categories/3-1.md)&nbsp;29 · [团队协作](categories/14-1.md)&nbsp;8 · [知识管理](categories/12-1.md)&nbsp;5 · [个人效率](categories/26-1.md)&nbsp;12 |
| **设计与创作** | [UI设计](categories/8-1.md)&nbsp;91 · [多媒体](categories/9-1.md)&nbsp;63 · [写作](categories/21-1.md)&nbsp;43 |
| **学习与商业** | [教育](categories/24-1.md)&nbsp;11 · [搜索](categories/20-1.md)&nbsp;54 · [产品管理](categories/25-1.md)&nbsp;20 |
| **其他** | [其他与待分类](categories/28-1.md) 1,138 |

来源记录保留不同仓库和路径。相同内容包只计一次，一个包可以出现在多个分类中。点击技能名查看对应提交的源码。

<!-- /generated -->

## 快速开始

使用 Python 3.11 或更高版本。建议在虚拟环境中运行以下命令。

```bash
git clone https://github.com/wendaojiurehao/OpenSkillsHub.git
cd OpenSkillsHub
python -m pip install -e .
python skillhub.py search "PDF" --limit 5
python skillhub.py serve
```

打开 [本地技能目录](http://127.0.0.1:8765)，按分类、许可线索或审核状态筛选。网页默认只读。

| 想做什么 | 在项目根目录运行 |
|---|---|
| 查找适合毕业论文的技能组合 | `python skillhub.py workflow "毕业论文"` |
| 对比两个技能 | `python skillhub.py compare 1f4830d966ca2e9d 38847bdd80f3c0fe` |
| 预览 Codex 安装路径和文件 | `python skillhub.py install b6d1a4791d87b89a --agent codex --dry-run` |
| 启动只读 MCP 服务 | `python skillhub.py mcp` |

安装器支持 Codex、Claude Code、Cursor、Gemini CLI、GitHub Copilot 和 OpenClaw。先用 `--dry-run` 核对[目标目录](docs/usage.md#安装与升级)。

## 收录与安全

技能名称链接到收录时的源码版本。安装器仅支持已归档的技能。机器翻译、分类和静态检查可能出错，使用前请核对原文、依赖与许可证。

[每日同步](https://github.com/wendaojiurehao/OpenSkillsHub/actions/workflows/sync.yml)自动发现公开仓库，逐包筛选新技能，收录通过的索引，合并更新 PR 并发布在线目录。外部贡献和新增源码归档仍需审核。查看[收录规则](docs/maintenance.md#自动收录) · [同步结果](reports/latest.json) · [安全说明](SECURITY.md) · [路线图](ROADMAP.md)

项目自有代码采用 [MIT 许可证](LICENSE)，上游内容保留原授权，详见[第三方声明](THIRD_PARTY_NOTICES.md)。
