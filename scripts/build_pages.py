"""Create a static, read-only site using only checked-in public catalog data."""

import json
import sys
from pathlib import Path

ASSETS = ("app.css", "app.js", "mark.svg", "stack.svg")
FIELDS = (
    "id",
    "name",
    "repository",
    "source_url",
    "source_path",
    "commit_sha",
    "package_hash",
    "first_seen_at",
    "categories",
    "primary_category",
    "description",
    "description_zh",
    "translation_zh",
    "findings",
    "license_evidence",
    "auto_indexed",
    "documentation_score",
    "dependency_files",
)


def build(target):
    if not __package__:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from catalog_view import describe

    target.mkdir(parents=True, exist_ok=True)
    allowed = {*ASSETS, "index.html", "skills.json"}
    if target.is_symlink() or any(
        p.name not in allowed or p.is_symlink() or not p.is_file()
        for p in target.iterdir()
    ):
        raise ValueError("Choose a dedicated Pages output directory")
    source = Path("web")
    html = (source / "index.html").read_text(encoding="utf8")
    html = html.replace("<html ", '<html data-catalog="./skills.json" ', 1)
    html = html.replace("本地管理", "归档技能").replace("本地归档", "仓库归档")
    html = html.replace(
        "<head>",
        """<head>
    <meta http-equiv="Content-Security-Policy" content="default-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'">
    <meta name="description" content="OpenSkillsHub 开源 Agent 技能目录，在线搜索、筛选、收藏并查看 GitHub 技能来源。">""",
        1,
    )
    if 'data-catalog="./skills.json"' not in html:
        raise ValueError("Missing static catalog entry point")
    for name in ASSETS:
        (target / name).write_bytes((source / name).read_bytes())
    (target / "index.html").write_text(html, encoding="utf8")
    rows = json.loads(Path("catalog/index.json").read_text(encoding="utf8"))
    public = []
    for row in rows:
        entry = {k: row.get(k) for k in FIELDS}
        entry["license"] = row.get("license_evidence", {}).get("candidate") or row.get(
            "license", "unknown"
        )
        entry["local_path"] = "仓库已归档" if row.get("local_path") else None
        public.append(describe(entry))
    (target / "skills.json").write_text(
        json.dumps(public, ensure_ascii=False, separators=(",", ":")), encoding="utf8"
    )
    return len(public)


if __name__ == "__main__":
    print(build(Path("dist/pages")), "records")
