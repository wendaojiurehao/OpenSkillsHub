import argparse
import json
import os
import re
import sys
from pathlib import Path as P

from jsonschema import Draft202012Validator

import lifecycle
import pipeline
import registry as reg
import retrieval
from services import mcp, search, serve


def validate(rows):
    schema = reg.read("catalog/schema.json")
    check = Draft202012Validator(schema)
    ids = set()
    for r in rows:
        check.validate(r)
        assert r["id"] not in ids and reg.repo(r["repository"]) == r["repository"]
        assert r["source_url"].startswith(
            "https://github.com/" + r["repository"] + "/blob/" + r["commit_sha"] + "/"
        )
        ids.add(r["id"])
        if r["local_path"]:
            package(r)
    assert all(not x["duplicate_of"] or x["duplicate_of"] in ids for x in rows)
    return len(ids)


def package(r):
    folder = P("skills/community/obra") / r["id"]
    if (
        not re.fullmatch("[a-f0-9]{16}", r["id"])
        or str(folder.as_posix()) != r["local_path"]
        or r["findings"]
    ):
        raise ValueError("未归档或需复核")
    if folder.resolve() != P.cwd() / folder or any(
        p.is_symlink() or not p.is_file() for p in folder.iterdir()
    ):
        raise ValueError("unsafe package")
    files = {p.name: p.read_bytes() for p in folder.iterdir() if p.name != "LICENSE"}
    if reg.fingerprint(files) != r["package_hash"]:
        raise ValueError("hash mismatch")
    files["LICENSE"] = (folder / "LICENSE").read_bytes()
    if (
        reg.sha(files["LICENSE"])
        != "a37e0e9697144819e1d965176ac4ae5bc3fa02d11e7812036bbcadf6dafe2400"
    ):
        raise ValueError("license mismatch")
    return files


def manage(r, dest, cmd, preview, pin=None):
    return lifecycle.change(r, dest, cmd, preview, package, pin)


def directory(rows, categories, english):
    other = dict(categories)
    lines = []
    for group in reg.read("config/navigation.json", []):
        links = []
        for label, (zh, en) in group["labels"].items():
            if label in other:
                path, count = other.pop(label)
                links.append(f"[{en if english else zh}]({path})&nbsp;{count:,}")
        if links:
            title = group["en" if english else "zh"]
            lines.append(f"| **{title}** | " + " · ".join(links) + " |")
    if other:
        title = "Other" if english else "其他"
        links = [f"[{k}]({p}) {n:,}" for k, (p, n) in other.items()]
        lines.append(f"| **{title}** | " + " · ".join(links) + " |")
    metrics = [
        len({r["package_hash"] for r in rows}),
        len({r["repository"] for r in rows}),
        len(categories),
        sum(bool(r["local_path"]) for r in rows),
    ]
    labels = (
        ["Distinct packages", "Source repositories", "Topics", "Local archives"]
        if english
        else ["去重技能包", "来源仓库", "收录分类", "本地归档"]
    )
    header = (
        "## Browse by topic\n\n| Area | Topics · package count |"
        if english
        else "## 分类导航\n\n| 领域 | 分类与技能包数量 |"
    )
    note = (
        "Packages can appear in several topics. Detail pages include Chinese annotations."
        if english
        else "同一个技能包可以归入多个分类。分类页支持翻页，点击技能名可查看源码。"
    )
    return "\n".join(
        [
            '<p align="center">'
            + " &nbsp; · &nbsp; ".join(
                f"<b>{n:,}</b>&nbsp;{label}"
                for label, n in zip(labels, metrics, strict=True)
            )
            + "</p>",
            "",
            header,
            "|---|---|",
            *lines,
            "",
            note,
        ]
    )


def pages(rows):
    unique = [x for x in rows if not x["duplicate_of"]]

    def write(path, text):
        p = P(path)
        p.parent.mkdir(exist_ok=True)
        p.write_text(text + "\n", encoding="utf8")

    def render(r):
        name = re.sub(r"[^\w .-]", " ", r["name"])
        summary = re.sub(r"[^\w .-]", " ", r.get("description_zh") or "")[:100].strip()
        if summary and r.get("translation_zh") == r.get("description_zh"):
            summary = "机译 · " + summary
        return f"- [{name}]({r['source_url']}) {summary} · {r['repository']} · {r['security_status']} · {r['id']}"

    categories = {}
    for n, k in enumerate(reg.config("categories"), 1):
        items = [r for r in unique if k in r["categories"]]
        if not items:
            continue
        for j in range(0, len(items), 100):
            path = f"categories/{n}-{j // 100 + 1}.md"
            categories[k] = (f"categories/{n}-1.md", len(items))
            page = j // 100 + 1
            last = (len(items) + 99) // 100
            nav = [
                "[全部分类](../README.md#分类导航)",
                "[English](../README_EN.md#browse-by-topic)",
            ]
            if last > 1:
                nav.extend(
                    f"**{i}**" if i == page else f"[{i}]({n}-{i}.md)"
                    for i in range(1, last + 1)
                )
            entries = []
            for r in items[j : j + 100]:
                name = re.sub(r"[^\w .-]", " ", r["name"])
                summary = re.sub(
                    r"[^\w .，。；、（）!?！？-]", " ", r.get("description_zh") or ""
                ).strip()
                if len(summary) > 94:
                    summary = summary[:94] + "…"
                if summary and r.get("translation_zh") == r.get("description_zh"):
                    summary = "机译 · " + summary
                status = "待复核" if r["findings"] else "未审核"
                if r["local_path"]:
                    status += " · 已归档"
                entries.append(
                    f"| [{name}]({r['source_url']})<br>\u0060{r['id']}\u0060 | {summary or '—'} | {r['repository']}<br>{status} |"
                )
            pager = " · ".join(nav)
            write(
                path,
                "\n".join(
                    [
                        f"# {k}",
                        "",
                        "共 "
                        + str(len(items))
                        + " 个技能包 · 第 "
                        + str(page)
                        + " / "
                        + str(last)
                        + " 页",
                        "",
                        pager,
                        "",
                        "| 技能与 ID | 简介 | 来源与状态 |",
                        "|---|---|",
                        *entries,
                        "",
                        pager,
                    ]
                ),
            )
    write(
        "rankings/documentation.md",
        "# 文档结构评分前 30 · 未验证运行效果\n\n"
        + "\n".join(
            map(
                render,
                sorted(
                    [x for x in unique if not x["findings"]],
                    key=lambda x: -x["documentation_score"],
                )[:30],
            )
        ),
    )
    write(
        "THIRD_PARTY_NOTICES.md",
        "# MIT · Jesse Vincent · 各归档目录内保留 LICENSE\n\n"
        + "\n".join(render(x) for x in rows if x["local_path"]),
    )
    write(
        "rankings/newest.md",
        "# 最近收录 · 仅按首次发现时间排列\n\n"
        + "\n".join(
            map(
                render,
                sorted(unique, key=lambda x: x["first_seen_at"], reverse=True)[:40],
            )
        ),
    )
    for file in ["README.md", "README_EN.md"]:
        original = P(file).read_text(encoding="utf8")
        before, start, tail = original.partition("<!-- generated -->")
        _, end, after = tail.partition("<!-- /generated -->")
        if not start or not end:
            raise ValueError(f"Missing generated markers in {file}")
        write(
            file,
            (
                before
                + start
                + "\n\n"
                + directory(rows, categories, file == "README_EN.md")
                + "\n\n"
                + end
                + after
            ).rstrip(),
        )


def main():
    a = argparse.ArgumentParser(description="OpenSkillsHub · 从仓库根目录运行")
    a.add_argument(
        "cmd",
        choices=[
            "init",
            "report",
            "observe",
            "update",
            "rollback",
            "workflow",
            "semantic",
            "translate",
            "import",
            "classify",
            "score",
            "deduplicate",
            "check",
            "build",
            "sync",
            "add",
            "discover",
            "list",
            "info",
            "search",
            "compare",
            "recommend",
            "stats",
            "audit",
            "validate",
            "export",
            "install",
            "uninstall",
            "installed",
            "serve",
            "dashboard",
            "mcp",
            "doctor",
            "config",
        ],
    )
    a.add_argument("args", nargs="*")
    a.add_argument("--limit", type=int, default=20)
    a.add_argument("--port", type=int, default=8765)
    a.add_argument("--category")
    a.add_argument("--dest")
    a.add_argument("--dry-run", action="store_true")
    a.add_argument("--json", action="store_true")
    a.add_argument("--resume", action="store_true")
    a.add_argument("--agent", choices=lifecycle.AGENTS)
    a.add_argument("--scope", choices=["project", "user"], default="project")
    a.add_argument("--pin")
    a.add_argument(
        "--mode", choices=["repositories", "code", "events"], default="repositories"
    )
    a.add_argument("--model", default="lsa")
    a.add_argument("--format", choices=["json", "jsonl", "csv"], default="json")
    a.add_argument("--period", choices=["daily", "weekly", "monthly"], default="daily")
    a.add_argument("--incremental", "--all", action="store_true")
    o = a.parse_args()
    c = o.cmd
    q = " ".join(o.args)
    rows = reg.read("catalog/index.json", [])
    sources = reg.config("sources") + reg.read("data/extra.json", [])
    if c == "mcp":
        return mcp()
    if c in ["serve", "dashboard"]:
        return serve(o.port, o.dest)
    if c == "observe":
        import insights

        result = insights.observe(rows)
    elif c == "workflow":
        result = retrieval.workflow(rows, q)
    elif c == "semantic":
        if o.model == "lsa":
            try:
                result = retrieval.latent(rows, q)[: o.limit]
            except ImportError:
                a.error("本地语义检索需要安装 numpy")
        else:
            result = retrieval.vector(rows, q, o.model)[: o.limit]
    elif c == "report":
        result = pipeline.report(rows, o.period)
    elif c == "translate":
        pipeline.translate(rows)
        validate(rows)
        reg.dump("catalog/index.json", rows)
        pages(rows)
        result = sum(bool(r.get("translation_zh")) for r in rows)
    elif c == "import":
        repos = [reg.repo(v) for v in reg.read(q)]
        for source in repos:
            reg.sync(source)
        sources = sorted(set(sources + repos))
        reg.dump("data/extra.json", sorted(set(sources) - set(reg.config("sources"))))
        result = reg.build(sources)
        rows = reg.read("catalog/index.json")
        validate(rows)
        pages(rows)
    elif c == "discover":
        result = pipeline.discover(o.mode, q, o.resume, o.limit, sources)
    elif c in ["build", "classify", "score", "deduplicate", "sync", "add"]:
        failures = []
        if c == "add":
            s = reg.repo(q)
            reg.sync(s)
            if s not in sources:
                sources.append(s)
                reg.dump(
                    "data/extra.json", sorted(set(sources) - set(reg.config("sources")))
                )
        if c == "sync":
            for s in sources:
                try:
                    reg.sync(s)
                except (OSError, ValueError, KeyError, reg.zipfile.BadZipFile) as e:
                    failures.append([s, str(e)])
            reg.dump("reports/network.json", failures)
        result = reg.build(sources)
        rows = reg.read("catalog/index.json")
        validate(rows)
        pages(rows)
        if failures:
            sys.exit(str(failures))
    elif c == "init":
        reg.database(rows)
        result = len(rows)
    elif c in ["validate", "check"]:
        result = validate(rows)
    elif c == "stats":
        result = reg.read("reports/latest.json")
    elif c == "doctor":
        result = {
            "python": sys.version,
            "token": bool(os.getenv("GITHUB_TOKEN")),
            "records": len(rows),
        }
    elif c == "config":
        result = sources
    elif c == "export":
        print(pipeline.export(rows, o.format))
        return
    elif c == "installed":
        result = [reg.read(p) for p in P("data/installed").glob("*.json")]
    elif c in ["install", "uninstall", "update", "rollback", "info", "compare"]:
        found = [x for x in rows if x["id"] in o.args]
        if len(found) != len(o.args) or not found:
            a.error("请指定有效 ID")
        if c in ["install", "uninstall", "update", "rollback"]:
            if o.agent and o.dest:
                a.error("指定 --agent 或 --dest 之一")
            if o.agent:
                o.dest = lifecycle.destination(o.agent, o.scope)
            if not o.dest or len(found) != 1:
                a.error("需一个 ID 和 --dest")
            result = manage(found[0], o.dest, c, o.dry_run, o.pin)
        else:
            result = found
    else:
        result = search(
            [
                r
                for r in rows
                if (not o.category or o.category in r["categories"])
                and (c != "audit" or r["findings"])
                and (c != "recommend" or not r["findings"])
                and (c == "audit" or not r["duplicate_of"])
            ],
            q,
        )[: o.limit]
        if not o.json:
            for r in result:
                print(r["id"], r["name"], r["primary_category"], r["security_status"])
            return
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
