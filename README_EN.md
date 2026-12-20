<p align="center">
  <img src="docs/assets/openskillshub.svg" width="100%" alt="OpenSkillsHub · Agent Skills Catalog">
</p>

<p align="center">
  <a href="https://wendaojiurehao.github.io/OpenSkillsHub/"><b>Browse the live catalog ↗</b></a>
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

**Find Agent Skills for your next task.** Browse by topic on GitHub, check the exact source revision, or search the local catalog offline in English and Chinese.

[Quick start](#quick-start) · [Latest additions](rankings/newest.md) · [Repository stats](rankings/repositories.md) · [Usage guide (中文)](docs/usage.md)

<details>
<summary>Preview the web interface</summary>

![OpenSkillsHub Web UI](docs/assets/web-ui.png)

[Mobile dark theme](docs/assets/web-mobile.png)

</details>

<!-- generated -->

<p align="center"><b>2,094</b>&nbsp;Distinct packages &nbsp; · &nbsp; <b>19</b>&nbsp;Source repositories &nbsp; · &nbsp; <b>27</b>&nbsp;Topics &nbsp; · &nbsp; <b>8</b>&nbsp;Local archives</p>

## Browse by topic

| Area | Topics · package count |
|---|---|
| **Development** | [Programming](categories/23-1.md)&nbsp;412 · [Frontend](categories/7-1.md)&nbsp;51 · [Backend](categories/22-1.md)&nbsp;6 · [Testing](categories/6-1.md)&nbsp;73 · [DevOps](categories/10-1.md)&nbsp;224 · [Security](categories/11-1.md)&nbsp;98 |
| **Agents & tools** | [Agents](categories/19-1.md)&nbsp;60 · [Skill authoring](categories/15-1.md)&nbsp;21 · [MCP & integrations](categories/16-1.md)&nbsp;887 · [AI & ML](categories/17-1.md)&nbsp;31 · [Automation](categories/13-1.md)&nbsp;7 |
| **Research & data** | [Research](categories/4-1.md)&nbsp;147 · [Academic writing](categories/1-1.md)&nbsp;9 · [Analytics](categories/5-1.md)&nbsp;8 · [Databases](categories/18-1.md)&nbsp;13 · [Finance](categories/2-1.md)&nbsp;1 · [Science](categories/27-1.md)&nbsp;5 |
| **Productivity** | [Office](categories/3-1.md)&nbsp;27 · [Collaboration](categories/14-1.md)&nbsp;8 · [Knowledge bases](categories/12-1.md)&nbsp;4 · [Personal tools](categories/26-1.md)&nbsp;5 |
| **Design & media** | [UI design](categories/8-1.md)&nbsp;48 · [Multimedia](categories/9-1.md)&nbsp;62 · [Writing](categories/21-1.md)&nbsp;21 |
| **Learning & business** | [Education](categories/24-1.md)&nbsp;7 · [Search](categories/20-1.md)&nbsp;28 · [Products](categories/25-1.md)&nbsp;10 |

Packages can appear in several topics. Detail pages include Chinese annotations.

<!-- /generated -->

## Quick start

Use Python 3.11 or later. Run these commands in a virtual environment.

```bash
git clone https://github.com/wendaojiurehao/OpenSkillsHub.git
cd OpenSkillsHub
python -m pip install -r requirements.txt
python skillhub.py search "PDF" --limit 5
python skillhub.py serve
```

Open [the local catalog](http://127.0.0.1:8765) to filter by topic, license evidence or review status. The web interface starts in read-only mode.

| Task | Run from the project root |
|---|---|
| Compare two skills | `python skillhub.py compare ID1 ID2` |
| Find steps for a research paper | `python skillhub.py workflow "毕业论文"` |
| Preview a Codex installation | `python skillhub.py install b6d1a4791d87b89a --agent codex --dry-run` |
| Start a read-only MCP server | `python skillhub.py mcp` |

Installation targets include Codex, Claude Code, Cursor, Gemini CLI, GitHub Copilot and OpenClaw. Inspect the target path with `--dry-run`.

## Sources and safety

The index links to specific commits. Only locally archived packages are available through the installer. Review the original code and license before use. Translations, classification and static checks can be wrong.

Daily [maintenance runs](https://github.com/wendaojiurehao/OpenSkillsHub/actions/workflows/sync.yml) propose changes for human review. [Report](reports/latest.json) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

Original code is [MIT licensed](LICENSE). [Third-party terms](THIRD_PARTY_NOTICES.md) apply to upstream materials.
