"""Derived catalog fields shared by CLI, MCP and the two web front ends."""

import re
import unicodedata
from urllib.parse import quote

ALIASES = {
    "docx": ("Word", "Word文档", "文字处理"),
    "xlsx": ("Excel", "电子表格", "Excel表格", "电子表格处理"),
    "pptx": ("PowerPoint", "PPT", "幻灯片", "演示文稿"),
    "pdf": ("PDF文档", "PDF处理"),
    "frontend-design": ("前端设计", "网页设计", "界面设计"),
    "webapp-testing": ("网页测试", "浏览器测试", "Web测试"),
    "literature-review": ("文献检索", "文献综述"),
    "skill-creator": ("创建技能", "技能开发"),
    "test-driven-development": ("TDD", "测试驱动开发"),
    "code-review": ("代码评审", "代码审查"),
    "requesting-code-review": ("请求代码评审", "发起代码审查"),
    "receiving-code-review": ("处理代码评审意见", "处理审查反馈"),
    "systematic-debugging": ("系统化调试", "调试排错", "根因分析"),
    "brainstorming": ("头脑风暴",),
    "writing-plans": ("编写计划", "制定实施计划"),
    "executing-plans": ("执行计划", "执行实施计划"),
    "dispatching-parallel-agents": ("并行代理", "并行子代理"),
    "using-git-worktrees": ("Git工作树", "多工作树"),
    "git-commit": ("提交信息", "Git提交"),
    "ci-cd-and-automation": ("持续集成", "持续部署", "持续交付"),
    "scientific-visualization": ("科研绘图", "科学可视化"),
    "matplotlib": ("数据可视化", "Python绘图"),
}
LICENSE_STATES = ("archived", "standard", "custom", "unknown")
PRIORITIES = ("high", "normal", "none")
LICENSE_TRACE_DATE = "2026-12-27"
# Optional reviewed clues from docs/review.md. A clue is emitted only when the
# row's (id, commit_sha, package_hash) exactly matches; changed revisions or
# package contents make the clue stale and omit it. These clues never affect
# license_state, review_priority, admission, installation, or archives.
LICENSE_TRACES = {
    (
        "df40649896f4a853",
        "be2a406907dbc61b73e6827ded415c96139d13a2",
        "093a0d7e858aaec74b2655bb174e16ad50bdd1b5616d68ab61111799afec0dca",
    ): {
        "repository": "ComposioHQ/awesome-claude-skills",
        "path": "langsmith-fetch/SKILL.md",
        "line_start": 484,
        "line_end": 484,
        "clue": "正文标注 MIT",
        "needs_confirmation": "完整许可文本与版权声明",
    },
    (
        "c4a8e2faa054500c",
        "18e8440f8e9eebe072fe1617bf19af957e942a97",
        "ebcda5408a870bdc834958b10a91deb965a67d8261b1676ee43caf0385934e86",
    ): {
        "repository": "vercel-labs/agent-skills",
        "path": "skills/composition-patterns/SKILL.md",
        "line_start": 9,
        "line_end": 9,
        "clue": "元数据标注 MIT",
        "needs_confirmation": "随附文件的授权范围",
    },
    (
        "4d22a63f8b8e5b06",
        "18e8440f8e9eebe072fe1617bf19af957e942a97",
        "3b61b2eccf57a7a768ab4c85ab83319f9b82a1845e0595f5b410307a1599ea0f",
    ): {
        "repository": "vercel-labs/agent-skills",
        "path": "skills/react-best-practices/SKILL.md",
        "line_start": 4,
        "line_end": 4,
        "clue": "元数据标注 MIT",
        "needs_confirmation": "随附文件的授权范围",
    },
    (
        "3dc6f8af265f9b74",
        "18e8440f8e9eebe072fe1617bf19af957e942a97",
        "8f5b55b2baab4a094ef6a4efb0929998145d1dfaedda34e15201fa00b5af211c",
    ): {
        "repository": "vercel-labs/agent-skills",
        "path": "skills/react-native-skills/SKILL.md",
        "line_start": 8,
        "line_end": 8,
        "clue": "元数据标注 MIT",
        "needs_confirmation": "随附文件的授权范围",
    },
    (
        "c6f2346529a9b1cc",
        "18e8440f8e9eebe072fe1617bf19af957e942a97",
        "dbbc4334370e7b6167c1d785ab617c2f908264d91664b9711e696841093d1410",
    ): {
        "repository": "vercel-labs/agent-skills",
        "path": "skills/react-view-transitions/SKILL.md",
        "line_start": 4,
        "line_end": 4,
        "clue": "元数据标注 MIT",
        "needs_confirmation": "随附文件的授权范围",
    },
    (
        "187be370d279d794",
        "18e8440f8e9eebe072fe1617bf19af957e942a97",
        "f0ea550d84accad18f0e6241842007e3b30b3c592f865a3771761fef56c087bc",
    ): {
        "repository": "vercel-labs/agent-skills",
        "path": "skills/vercel-optimize/README.md",
        "line_start": 89,
        "line_end": 91,
        "clue": "技能 README 标注 MIT",
        "needs_confirmation": "完整许可文本与版权声明",
    },
    (
        "266856eafd7414e2",
        "be2a406907dbc61b73e6827ded415c96139d13a2",
        "47559a917d487b3cf9b995b8d41b55c79ea294956706f8e66e1e8e76eec6e072",
    ): {
        "repository": "ComposioHQ/awesome-claude-skills",
        "path": "twitter-algorithm-optimizer/SKILL.md",
        "line_start": 4,
        "line_end": 4,
        "clue": "AGPL-3.0，附注提及 Twitter 算法源码",
        "needs_confirmation": "声明是否涵盖技能本身",
    },
    (
        "5146b0aee53df78b",
        "be2a406907dbc61b73e6827ded415c96139d13a2",
        "6be6738551488389f8db461690fd42cbd6b2d4ae96c40dd1721cf8bb5ecf860f",
    ): {
        "repository": "ComposioHQ/awesome-claude-skills",
        "path": "skill-share/SKILL.md",
        "line_start": 4,
        "line_end": 4,
        "clue": "指向 LICENSE.txt",
        "needs_confirmation": "固定版本的技能目录缺少该文件",
    },
}


def license_trace(row):
    """Return an optional trace bound to ID, commit and package hash."""
    key = (row.get("id"), row.get("commit_sha"), row.get("package_hash"))
    entry = LICENSE_TRACES.get(key)
    if entry is None:
        return None
    uid, commit, package_hash = key
    path = entry["path"]
    anchor = f"L{entry['line_start']}"
    if entry["line_end"] != entry["line_start"]:
        anchor += f"-L{entry['line_end']}"
    return {
        **entry,
        "id": uid,
        "commit_sha": commit,
        "package_hash": package_hash,
        "url": (
            f"https://github.com/{entry['repository']}/blob/"
            f"{commit}/{quote(path, safe='/')}#{anchor}"
        ),
        "reviewed_on": LICENSE_TRACE_DATE,
    }


def normalize(text):
    return unicodedata.normalize("NFKC", text).casefold().strip()


def license_state(row):
    if row.get("local_path"):
        return "archived"
    candidate = row.get("license_evidence", {}).get("candidate") or row.get("license")
    if not candidate or candidate == "unknown":
        return "unknown"
    if candidate in {"MIT", "Apache-2.0", "CC-BY-SA-4.0", "BSD-3-Clause", "AGPL-3.0", "GPL-3.0", "MPL-2.0"}:
        return "standard"
    return "custom"


def priority(row):
    hits = row["findings"]
    if not hits:
        return "none"
    if any(not path.lower().endswith((".md", ".mdx", ".rst", ".txt")) for path, _, _ in hits):
        return "high"
    return "normal"


def describe(row):
    result = dict(
        row,
        license_state=license_state(row),
        review_priority=priority(row),
        aliases=ALIASES.get(normalize(row["name"]), ()),
    )
    trace = license_trace(row)
    if trace is not None:
        result["license_trace"] = trace
    else:
        result.pop("license_trace", None)
    return result


def near_name(query, name):
    """One omission, insertion, substitution or adjacent swap, only for name hints."""
    if abs(len(name) - len(query)) > 1 or query == name:
        return False
    if len(name) < len(query):
        query, name = name, query
    i = next((i for i, (a, b) in enumerate(zip(query, name)) if a != b), len(query))
    if len(name) != len(query):
        return query[i:] == name[i + 1:]
    return query[i + 1:] == name[i + 1:] or (
        query[i:i + 2] == name[i:i + 2][::-1] and query[i + 2:] == name[i + 2:]
    )


def suggestions(rows, query):
    query = normalize(query)
    if not re.fullmatch(r"[a-z][a-z0-9_-]{3,63}", query) or re.fullmatch(r"[a-f0-9]{16}", query):
        return []
    names = {r["name"] for r in rows if near_name(query, normalize(r["name"]))}
    return sorted(names)[:3]
