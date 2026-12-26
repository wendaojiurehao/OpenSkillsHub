"""Derived catalog fields shared by CLI, MCP and the two web front ends."""

import re
import unicodedata

ALIASES = {
    "docx": ("Word", "Word文档", "文字处理"),
    "xlsx": ("Excel", "电子表格", "Excel表格"),
    "pptx": ("PowerPoint", "PPT", "幻灯片", "演示文稿"),
    "pdf": ("PDF文档", "PDF处理"),
    "frontend-design": ("前端设计", "网页设计", "界面设计"),
    "webapp-testing": ("网页测试", "浏览器测试", "Web测试"),
    "literature-review": ("文献检索", "文献综述"),
    "skill-creator": ("创建技能", "技能开发"),
    "test-driven-development": ("TDD", "测试驱动开发"),
}
LICENSE_STATES = ("archived", "standard", "custom", "unknown")
PRIORITIES = ("high", "normal", "none")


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
    return dict(
        row,
        license_state=license_state(row),
        review_priority=priority(row),
        aliases=ALIASES.get(normalize(row["name"]), ()),
    )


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
