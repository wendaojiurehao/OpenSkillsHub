<p align="center">
  <img src="docs/assets/openskillshub.svg" width="100%" alt="OpenSkillsHub · Agent Skills Catalog">
</p>

<p align="center">
  <a href="https://wendaojiurehao.github.io/OpenSkillsHub/"><b>Browse online ↗</b></a>　·　
  <a href="docs/usage.md">User guide (中文)</a>　·　
  <a href="rankings/documentation.md">Documentation scores</a>　·　
  <a href="reports/README.md">Reports</a>
</p>

<p align="center">
  <a href="https://github.com/wendaojiurehao/OpenSkillsHub/actions/workflows/check.yml"><img src="https://github.com/wendaojiurehao/OpenSkillsHub/actions/workflows/check.yml/badge.svg?branch=main" alt="CI"></a>
  <a href="https://github.com/wendaojiurehao/OpenSkillsHub/actions/workflows/sync.yml"><img src="https://github.com/wendaojiurehao/OpenSkillsHub/actions/workflows/sync.yml/badge.svg" alt="Index maintenance"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%2B-316e98?logo=python&amp;logoColor=white" alt="Python 3.11+"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-147d6d" alt="MIT"></a>
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <b>English</b>
</p>

**Search Agent Skills by task, then inspect the exact upstream commit.** The online catalog works without signing in. Run locally to preview installs and manage versions.

[Browse by topic](#browse-by-topic) · [Quick start](#quick-start) · [New arrivals](rankings/newest.md) · [Repository activity](rankings/repositories.md) · [Contributing](CONTRIBUTING.md)

<details>
<summary>Preview the web interface</summary>

![OpenSkillsHub Web UI](docs/assets/web-ui.png)

[Mobile dark theme](docs/assets/web-mobile.png)

</details>

<!-- generated -->

<p align="center"><b>3,628</b>&nbsp;Records &nbsp; · &nbsp; <b>3,562</b>&nbsp;Distinct packages &nbsp; · &nbsp; <b>100</b>&nbsp;Repositories &nbsp; · &nbsp; <b>28</b>&nbsp;Topics &nbsp; · &nbsp; <b>8</b>&nbsp;Archives</p>

## Browse by topic

| Area | Topics · package count |
|---|---|
| **Development** | [Programming](categories/23-1.md)&nbsp;482 · [Frontend](categories/7-1.md)&nbsp;60 · [Backend](categories/22-1.md)&nbsp;10 · [Testing](categories/6-1.md)&nbsp;135 · [DevOps](categories/10-1.md)&nbsp;255 · [Security](categories/11-1.md)&nbsp;121 |
| **Agents & tools** | [Agents](categories/19-1.md)&nbsp;104 · [Skill authoring](categories/15-1.md)&nbsp;34 · [MCP & integrations](categories/16-1.md)&nbsp;893 · [AI & ML](categories/17-1.md)&nbsp;33 · [Automation](categories/13-1.md)&nbsp;8 |
| **Research & data** | [Research](categories/4-1.md)&nbsp;164 · [Academic writing](categories/1-1.md)&nbsp;9 · [Analytics](categories/5-1.md)&nbsp;8 · [Databases](categories/18-1.md)&nbsp;17 · [Finance](categories/2-1.md)&nbsp;3 · [Science](categories/27-1.md)&nbsp;11 |
| **Productivity** | [Office](categories/3-1.md)&nbsp;29 · [Collaboration](categories/14-1.md)&nbsp;8 · [Knowledge bases](categories/12-1.md)&nbsp;5 · [Personal tools](categories/26-1.md)&nbsp;12 |
| **Design & media** | [UI design](categories/8-1.md)&nbsp;91 · [Multimedia](categories/9-1.md)&nbsp;62 · [Writing](categories/21-1.md)&nbsp;42 |
| **Learning & business** | [Education](categories/24-1.md)&nbsp;11 · [Search](categories/20-1.md)&nbsp;52 · [Products](categories/25-1.md)&nbsp;20 |
| **Other** | [其他与待分类](categories/28-1.md) 1,103 |

Identical packages from multiple sources count once. One package may appear in several topics. Detail pages include Chinese annotations.

<!-- /generated -->

## Quick start

Use Python 3.11 or later. Run these commands in a virtual environment.

```bash
git clone https://github.com/wendaojiurehao/OpenSkillsHub.git
cd OpenSkillsHub
python -m pip install -e .
python skillhub.py search "PDF" --limit 5
python skillhub.py serve
```

Open [the local catalog](http://127.0.0.1:8765) to filter by topic, license evidence or review status. The web interface starts in read-only mode.

| Task | Run from the project root |
|---|---|
| Compare two skills | `python skillhub.py compare 1f4830d966ca2e9d 38847bdd80f3c0fe` |
| Find steps for a research paper | `python skillhub.py workflow "毕业论文"` |
| Preview a Codex installation | `python skillhub.py install b6d1a4791d87b89a --agent codex --dry-run` |
| Start a read-only MCP server | `python skillhub.py mcp` |

Installation targets include Codex, Claude Code, Cursor, Gemini CLI, GitHub Copilot and OpenClaw. Inspect the target path with `--dry-run`.

## Sources and safety

The index links to specific commits. Only locally archived packages are available through the installer. Review the original code and license before use. Translations, classification and static checks can be wrong.

Daily [maintenance runs](https://github.com/wendaojiurehao/OpenSkillsHub/actions/workflows/sync.yml) discover public repositories, screen individual skills, index accepted metadata, merge the update PR and publish the site. External contributions and source archives still require review. [Latest report](reports/latest.json) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

Original code is [MIT licensed](LICENSE). [Third-party terms](THIRD_PARTY_NOTICES.md) apply to upstream materials.
