import argparse
import json
import os
import re
import sys
from pathlib import Path as P
from urllib.parse import quote

from jsonschema import Draft202012Validator

import catalog_view
import lifecycle
import pipeline
import registry as reg
import retrieval
from services import mcp, search, serve


def validate(rows):
    schema = reg.read("catalog/schema.json")
    check = Draft202012Validator(schema)
    if not isinstance(rows, list):
        raise TypeError("索引必须是数组")
    ids = set()
    canonical = {}
    for row in rows:
        check.validate(row)
        uid = row["id"]
        source = reg.repo(row["repository"])
        path = row["source_path"]
        expected_id = reg.sha((source.lower() + "/" + path).encode())[:16]
        if (
            source != row["repository"]
            or not reg.safe(path)
            or uid in ids
            or uid != expected_id
        ):
            raise ValueError(f"来源路径或 ID 不一致 · {uid}")
        ids.add(uid)
        expected_url = (
            f"https://github.com/{source}/blob/{row['commit_sha']}/{quote(path)}"
        )
        if row["source_url"] != expected_url:
            raise ValueError(f"来源链接与版本不一致 · {uid}")
        if row["primary_category"] not in row["categories"]:
            raise ValueError(f"主分类不一致 · {uid}")
        if bool(row["findings"]) != (row["security_status"] == "REVIEW_REQUIRED"):
            raise ValueError(f"审核状态不一致 · {uid}")
        digest = row["package_hash"]
        if row["duplicate_of"] != canonical.get(digest):
            raise ValueError(f"重复记录关联不一致 · {uid}")
        canonical.setdefault(digest, uid)
        if row["local_path"]:
            package(row)
    return len(ids)


def package(r):
    folder = P("skills/community/obra") / r["id"]
    if (
        not re.fullmatch("[a-f0-9]{16}", r["id"])
        or str(folder.as_posix()) != r["local_path"]
        or r.get("repository") != "obra/superpowers"
        or reg.read("config/archives.json", {}).get(r["id"]) != r["package_hash"]
        or r.get("commit_sha") != "522986dabe61efd8bee711a6ffe30df679cf6195"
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
        len(rows),
        len({r["package_hash"] for r in rows}),
        len({r["repository"] for r in rows}),
        len(categories),
        sum(bool(r["local_path"]) for r in rows),
    ]
    labels = (
        ["Records", "Distinct packages", "Repositories", "Topics", "Archives"]
        if english
        else ["来源记录", "去重技能包", "来源仓库", "收录分类", "本地归档"]
    )
    header = (
        "## Browse by topic\n\n| Area | Topics · package count |"
        if english
        else "## 分类导航\n\n| 领域 | 分类与技能包数量 |"
    )
    note = (
        "Identical packages from multiple sources count once. One package may appear in several topics. Detail pages include Chinese annotations."
        if english
        else "来源记录保留不同仓库和路径。相同内容包只计一次，一个包可以出现在多个分类中。点击技能名查看对应提交的源码。"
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
    start, end = b"<!-- generated -->", b"<!-- /generated -->"
    templates = {}
    for file in ("README.md", "README_EN.md"):
        original = P(file).read_bytes()
        before, _, tail = original.partition(start)
        _, closing, after = tail.partition(end)
        if not closing or original.count(start) != 1 or original.count(end) != 1:
            raise ValueError(f"Invalid generated markers in {file}")
        templates[file] = (before, after, b"\r\n" if tail.startswith(b"\r\n") else b"\n")

    def write(path, text):
        p = P(path)
        p.parent.mkdir(exist_ok=True)
        p.write_text(text + "\n", encoding="utf8")

    def heading(r):
        name = re.sub(r"[^\w .-]", " ", r["name"]).strip() or r["id"]
        return f"[{name}]({r['source_url']})"

    def description(r):
        raw = r.get("description_zh") or r["description"]
        text = re.sub(r"[^\w .，。；、（）!?！？-]", " ", raw).strip()
        text = " ".join(text.split())
        if len(text) > 94:
            text = text[:94] + "…"
        return ("机译 · " if raw == r.get("translation_zh") else "") + text

    def status(r):
        label = "待复核" if r["findings"] else "自动筛选通过" if r.get("auto_indexed") else "未审核"
        return label + (" · 已归档" if r["local_path"] else "")

    categories = {}
    generated = set()
    for n, k in enumerate(reg.config("categories"), 1):
        items = [r for r in unique if k in r["categories"]]
        if not items:
            continue
        for j in range(0, len(items), 100):
            path = f"categories/{n}-{j // 100 + 1}.md"
            generated.add(P(path))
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
                entries.append(
                    f"| {heading(r)}<br>\u0060{r['id']}\u0060 | {description(r)} | {r['repository']}<br>{status(r)} |"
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
    back = "[技能目录](../README.md#分类导航) · [来源热度](repositories.md)"
    best = sorted(
        (x for x in unique if not x["findings"]),
        key=lambda x: (-x["documentation_score"], x["name"].casefold(), x["id"]),
    )[:30]
    write(
        "rankings/documentation.md",
        "\n".join(
            [
                "# 文档结构评分",
                "",
                back + " · [最近收录](newest.md)",
                "",
                "按分数降序列出前 30 个不同内容包，同分按名称排序。排除静态检查命中的条目。",
                "",
                "总分 100。描述长度占 30 分，章节和代码块各 20 分，示例关键词与已核实的 MIT 授权各 15 分。分数不代表运行效果或安全性。",
                "",
                "| 分数 | 技能 | 主分类 | 来源 |",
                "|---:|---|---|---|",
                *(
                    f"| **{r['documentation_score']}** | {heading(r)} | {r['primary_category']} | {r['repository']} |"
                    for r in best
                ),
            ]
        ),
    )
    write(
        "THIRD_PARTY_NOTICES.md",
        "\n".join(
            [
                "# 第三方技能与授权",
                "",
                "[返回首页](README.md) · [安全说明](SECURITY.md) · [申请更正或移除](CONTRIBUTING.md)",
                "",
                "下表列出仓库内实际分发的第三方技能。每个归档保留 Jesse Vincent 的版权声明及 MIT 许可证。点击技能名查看上游固定版本。",
                "",
                "| 技能 | 用途 | 本地文件 | 许可证 |",
                "|---|---|---|---|",
                *(
                    f"| {heading(r)} | {description(r)} | [目录]({r['local_path']}/) | [MIT]({r['local_path']}/LICENSE) |"
                    for r in rows
                    if r["local_path"]
                ),
                "",
                "其余索引条目的原始内容和描述归上游权利人所有。使用或分发前请核对对应版本的授权。",
            ]
        ),
    )
    newest = sorted(unique, key=lambda x: x["first_seen_at"], reverse=True)[:40]
    write(
        "rankings/newest.md",
        "\n".join(
            [
                "# 最近收录",
                "",
                back + " · [文档评分](documentation.md)",
                "",
                "按本目录首次记录时间列出最近 40 个不同内容包。时间使用 UTC，与上游发布日期可能不同。",
                "",
                "| 收录时间（UTC） | 技能 | 主分类 | 审核状态 |",
                "|---|---|---|---|",
                *(
                    f"| {r['first_seen_at'][:19].replace('T', ' ')} | {heading(r)} | {r['primary_category']} | {status(r)} |"
                    for r in newest
                ),
            ]
        ),
    )
    for file, (before, after, newline) in templates.items():
        body = directory(rows, categories, file == "README_EN.md")
        block = ("\n\n" + body + "\n\n").encode().replace(b"\n", newline)
        P(file).write_bytes(before + start + block + end + after)

    # Keep old bookmarks working without publishing obsolete entries.
    for path in P("categories").glob("*.md"):
        if path in generated or not re.fullmatch(r"[0-9]+-[0-9]+\.md", path.name):
            continue
        if path.is_symlink() or not path.is_file():
            continue
        lines = path.read_text(encoding="utf8").splitlines()
        if (
            len(lines) >= 10
            and lines[4].startswith("[全部分类](../README.md#分类导航) · [English]")
            and lines[6] == "| 技能与 ID | 简介 | 来源与状态 |"
            and lines[-1] == lines[4]
        ):
            write(path, "# 分类页已更新\n\n请从[全部分类](../README.md#分类导航)查看最新目录。")


def review_history(row, decision=None, reason=None, reviewer=None):
    """Record an observation for a specific revision, without granting permissions."""
    if not re.fullmatch("[0-9a-f]{16}", row["id"]):
        raise ValueError("无效的技能 ID")
    path = P("data/reviews") / (row["id"] + ".json")
    records = reg.read(path, [])
    if not isinstance(records, list) or any(
        not isinstance(entry, dict) or not isinstance(entry.get("evidence"), dict)
        for entry in records
    ):
        raise ValueError(f"复核记录格式错误，请检查 {path}")
    evidence = {key: row[key] for key in ("id", "source_url", "commit_sha", "package_hash", "findings")}
    evidence["license"] = row.get("license")
    evidence["license_evidence"] = row.get("license_evidence")
    if decision:
        if not reviewer or not reviewer.strip() or not reason or not reason.strip():
            raise ValueError("记录复核需要 --reviewer 和 --reason")
        records.append(
            {
                "time": reg.now(),
                "reviewer": reviewer.strip(),
                "decision": decision,
                "reason": reason.strip(),
                "evidence": evidence,
            }
        )
        reg.dump(path, records)
    return [dict(entry, current=entry["evidence"] == evidence) for entry in records]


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
            "related",
            "stats",
            "audit",
            "review",
            "validate",
            "export",
            "install",
            "uninstall",
            "installed",
            "batch-install",
            "batch-uninstall",
            "export-manifest",
            "serve",
            "dashboard",
            "mcp",
            "doctor",
            "config",
        ],
    )
    a.add_argument("args", nargs="*")
    a.add_argument("--limit", type=int, help="返回数量，related 默认 5，其他命令默认 20")
    a.add_argument("--port", type=int, default=8765)
    a.add_argument("--category")
    a.add_argument("--license-state", choices=catalog_view.LICENSE_STATES)
    a.add_argument("--priority", choices=catalog_view.PRIORITIES)
    a.add_argument("--decision", choices=["follow-up", "confirmed", "false-positive"])
    a.add_argument("--reviewer")
    a.add_argument("--reason")
    a.add_argument("--dest")
    a.add_argument("--manifest", help="从已导出的 JSON 清单预览批量安装")
    a.add_argument("--confirm", help="应用已核对的批量操作预览")
    a.add_argument("--dry-run", action="store_true")
    a.add_argument("--json", action="store_true")
    a.add_argument("--resume", action="store_true")
    a.add_argument("--intake", action="store_true", help="同步时自动发现、审核并索引新技能")
    a.add_argument("--agent", choices=lifecycle.AGENTS)
    a.add_argument("--scope", choices=["project", "user"], default="project")
    a.add_argument("--pin")
    a.add_argument(
        "--mode", choices=["repositories", "code", "events"], default="repositories"
    )
    a.add_argument("--model", default="lsa")
    a.add_argument("--format", choices=["json", "jsonl", "csv"], default="json")
    a.add_argument("--period", choices=["daily", "weekly", "monthly"], default="daily")
    sync_mode = a.add_mutually_exclusive_group()
    sync_mode.add_argument(
        "--incremental",
        action="store_true",
        help="检查上游版本，跳过未变化的快照（默认）",
    )
    sync_mode.add_argument(
        "--all", action="store_true", help="重新下载所有来源，保留归档版本锁定"
    )
    o = a.parse_args()
    c = o.cmd
    if o.limit is None:
        o.limit = 5 if c == "related" else 20
    if c == "related" and (len(o.args) != 1 or o.category is not None):
        a.error("related 需要一个技能 ID，不支持 --category")
    batch_commands = {"batch-install", "batch-uninstall"}
    if o.confirm is not None and (c not in batch_commands or o.dry_run):
        a.error("--confirm 仅用于批量操作，不能与 --dry-run 同时使用")
    if o.manifest is not None and c != "batch-install":
        a.error("--manifest 仅用于 batch-install")
    if c in batch_commands | {"export-manifest"} and (
        not o.dest or o.agent or o.pin or o.scope != "project" or (c == "export-manifest" and o.args)
    ):
        a.error("请显式指定 --dest，清单导出不接受 ID，批量操作不接受平台或版本覆盖")
    if (o.priority or o.license_state) and c not in {"audit", "list", "search", "recommend"}:
        a.error("--priority 和 --license-state 仅适用于 audit、list、search、recommend")
    if c == "audit" and o.priority == "none":
        a.error("audit 仅显示静态检查命中项，请用 list --priority none")
    if any(x is not None for x in (o.decision, o.reason, o.reviewer)) and (
        c != "review" or not o.decision
    ):
        a.error("复核参数仅用于 review ID --decision ... --reviewer ... --reason ...")
    if o.dry_run and c not in batch_commands | {"install", "uninstall", "update", "rollback"}:
        a.error("--dry-run 仅适用于安装、卸载、升级、回滚和批量安装或卸载")
    if o.limit < 1:
        a.error("--limit 只能是正数")
    if c != "sync" and (o.incremental or o.all):
        a.error("--incremental 和 --all 仅用于 sync")
    if o.intake and (c != "sync" or o.limit > 30):
        a.error("--intake 仅用于 sync，每轮新来源上限为 30")
    q = " ".join(o.args)
    root = P(".")
    if not P("config/sources.yaml").is_file() or not P("catalog/schema.json").is_file():
        bundled = P(__file__).resolve().parent / "openskillshub_data"
        readable = {
            "list", "search", "recommend", "related", "workflow", "info", "compare", "audit",
            "doctor", "export", "serve", "dashboard", "mcp", "semantic",
        }
        if (
            c not in readable or o.dest or o.agent or (c == "semantic" and o.model != "lsa")
            or not (bundled / "catalog/index.json").is_file()
        ):
            a.error("请从 OpenSkillsHub 仓库根目录运行此操作，需包含 config 和 catalog 目录")
        root = bundled
    rebuild = {"import", "build", "classify", "score", "deduplicate", "sync", "add"}
    needs_index = c not in rebuild | {"config", "doctor", "discover", "installed", "stats"}
    if needs_index and not (root / "catalog/index.json").is_file():
        a.error("缺少 catalog/index.json，请恢复索引后重试")
    if c in {"serve", "dashboard"} and not 1 <= o.port <= 65535:
        a.error("--port 应在 1 到 65535 之间")
    if c == "mcp":
        return mcp(root)
    if c in ["serve", "dashboard"]:
        return serve(o.port, o.dest, root=root)
    rows = reg.read(root / "catalog/index.json", [])
    if c in rebuild | {"discover", "config"}:
        sources = reg.config("sources") + reg.read("data/extra.json", [])
    if c in batch_commands | {"export-manifest"}:
        import skill_batch

        try:
            if c == "export-manifest":
                result = skill_batch.export_manifest(o.dest)
            else:
                result = skill_batch.run(
                    rows, o.dest, c.removeprefix("batch-"), o.args, package,
                    manifest=o.manifest, confirm=o.confirm,
                )
        except (ValueError, OSError, KeyError, TypeError, RecursionError) as exc:
            a.error(str(exc))
    elif c == "observe":
        import insights

        result = insights.observe(rows)
    elif c == "workflow":
        result = retrieval.workflow(rows, q)
    elif c == "related":
        try:
            result = retrieval.related(rows, q, limit=o.limit)
        except ValueError as exc:
            a.error(str(exc))
        if not o.json:
            for row in result:
                print(row["id"], row["name"], row["primary_category"], row["repository"])
            return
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
        result = reg.build(sources, validator=validate)
        rows = reg.read("catalog/index.json")
        validate(rows)
        pages(rows)
    elif c == "discover":
        result = pipeline.discover(o.mode, q, o.resume, o.limit, sources)
    elif c in rebuild:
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
                    reg.sync(s, force=o.all)
                except (OSError, ValueError, KeyError, reg.zipfile.BadZipFile) as e:
                    failures.append([s, str(e)])
            reg.dump("reports/network.json", failures)
            if failures:
                sys.exit("来源同步不完整，未重建索引。请查看 reports/network.json")
        if o.intake:
            import intake

            admission = {}

            def review(current, previous):
                accepted, audit = intake.review(current, previous, sources, o.limit)
                admission.update(audit)
                return accepted

            result = reg.build(sources, validator=validate, review=review)
            reg.dump(intake.REPORT, admission)
        else:
            result = reg.build(sources, validator=validate)
        rows = reg.read("catalog/index.json")
        validate(rows)
        pages(rows)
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
            "catalog": "workspace" if root == P(".") else "bundled",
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
    elif c in ["install", "uninstall", "update", "rollback", "info", "compare", "review"]:
        by_id = {x["id"]: x for x in rows}
        count = 2 if c == "compare" else 1
        if len(o.args) != count or len(set(o.args)) != count or any(k not in by_id for k in o.args):
            a.error(f"{c} 需要 {count} 个有效且不重复的 ID")
        found = [by_id[k] for k in o.args]
        if c == "review":
            try:
                result = review_history(found[0], o.decision, o.reason, o.reviewer)
            except (OSError, ValueError) as exc:
                a.error(str(exc))
        elif c in ["install", "uninstall", "update", "rollback"]:
            if o.agent and o.dest:
                a.error("指定 --agent 或 --dest 之一")
            if o.agent:
                o.dest = lifecycle.destination(o.agent, o.scope)
            if not o.dest or len(found) != 1:
                a.error("需一个 ID 和 --dest")
            result = manage(found[0], o.dest, c, o.dry_run, o.pin)
        elif c == "info":
            result = [catalog_view.describe(found[0])]
        else:
            result = found
    else:
        candidates = [
            r for r in rows
            if (not o.category or o.category in r["categories"])
            and (c != "audit" or r["findings"])
            and (c != "recommend" or not r["findings"])
            and (not o.priority or catalog_view.priority(r) == o.priority)
            and (not o.license_state or catalog_view.license_state(r) == o.license_state)
        ]
        result = search(candidates, q, unique=c != "audit")
        if c == "audit":
            result.sort(key=lambda r: catalog_view.priority(r) != "high")
        result = result[:o.limit]
        if c == "audit" or o.priority or o.license_state:
            result = [catalog_view.describe(r) for r in result]
        if not o.json:
            if c == "search" and not result:
                hints = catalog_view.suggestions(candidates, q)
                if hints:
                    print("可能想搜索：" + "、".join(hints), file=sys.stderr)
            for r in result:
                labels = [r["review_priority"], r["license_state"]] if "review_priority" in r else []
                print(r["id"], r["name"], r["primary_category"], r["security_status"], *labels)
            return
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
