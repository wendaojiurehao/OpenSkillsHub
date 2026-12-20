import argparse
import json
import os
import re
import sys
import urllib.parse
from pathlib import Path as P

from jsonschema import Draft202012Validator

import registry as reg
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


def manage(r, dest, cmd, preview):
    files = package(r)
    if not re.fullmatch("[a-z0-9-]+", r["name"]):
        raise ValueError("unsafe name")
    root = P(dest).absolute()
    if root.resolve() != root:
        raise ValueError("unsafe path")
    target = root / r["name"]
    plan = {
        "target": str(target),
        "files": list(files),
        "status": r["security_status"],
        "source": r["source_url"],
        "preview": preview,
    }
    if preview:
        return plan
    record = P("data/installed") / (reg.sha(str(target).encode()) + ".json")
    if cmd == "install":
        target.mkdir(parents=True, exist_ok=False)
        for f, b in files.items():
            with (target / f).open("xb") as out:
                out.write(b)
        reg.dump(
            record,
            {"id": r["id"], "hash": reg.fingerprint(files), "target": str(target)},
        )
    else:
        meta = reg.read(record, {})
        if (
            meta.get("id") != r["id"]
            or target.resolve() != target
            or any(x.is_symlink() or not x.is_file() for x in target.iterdir())
            or reg.fingerprint({x.name: x.read_bytes() for x in target.iterdir()})
            != meta.get("hash")
        ):
            raise ValueError("非托管目录或文件已修改")
        for x in target.iterdir():
            x.unlink()
        target.rmdir()
        record.unlink()
    return plan


def pages(rows):
    unique = [x for x in rows if not x["duplicate_of"]]

    def write(path, text):
        p = P(path)
        p.parent.mkdir(exist_ok=True)
        p.write_text(text + "\n", encoding="utf8")

    def render(r):
        name = re.sub(r"[^\w .-]", " ", r["name"])
        summary = re.sub(r"[^\w .-]", " ", r.get("description_zh") or "")
        return f"- [{name}]({r['source_url']}) {summary} · {r['repository']} · {r['security_status']} · {r['id']}"

    links = []
    for n, k in enumerate(reg.config("categories"), 1):
        items = [r for r in unique if k in r["categories"]]
        if not items:
            continue
        for j in range(0, len(items), 100):
            path = f"categories/{n}-{j // 100 + 1}.md"
            links.append(f"- [{k} · {j + 1}–{min(j + 100, len(items))}]({path})")
            write(
                path,
                f"# {k}\n\n[目录](../README.md)\n\n"
                + "\n".join(map(render, items[j : j + 100])),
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
    for file in ["README.md", "README_EN.md"]:
        src = P(file).read_text(encoding="utf8").split("<!-- generated -->")[0]
        write(
            file,
            src
            + "<!-- generated -->\n\n"
            + f"**{len(unique)} packages · {len(rows)} records · {len({x['repository'] for x in rows})} repositories**\n\n"
            + "\n".join(links),
        )


def main():
    a = argparse.ArgumentParser(description="OpenSkillsHub · 从仓库根目录运行")
    a.add_argument(
        "cmd",
        choices=[
            "init",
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
    o = a.parse_args()
    c = o.cmd
    q = " ".join(o.args)
    rows = reg.read("catalog/index.json", [])
    sources = reg.config("sources") + reg.read("data/extra.json", [])
    if c == "mcp":
        return mcp()
    if c in ["serve", "dashboard"]:
        return serve(o.port)
    if c == "discover":
        query = q or "topic:agent-skills"
        state = reg.read("data/search.json", {}) if o.resume else {}
        page = state.get(query, 1)
        found = reg.get(
            "https://api.github.com/search/repositories?"
            + urllib.parse.urlencode({"q": query, "page": page, "per_page": 100})
        )
        result = [
            x["full_name"] for x in found["items"] if x["full_name"] not in sources
        ]
        reg.dump(f"data/candidates/{reg.sha(query.encode())[:10]}-{page}.json", result)
        state[query] = page + 1
        reg.dump("data/search.json", state)
        result = result[: o.limit]
    elif c in ["build", "sync", "add"]:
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
    elif c == "validate":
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
        result = rows
    elif c == "installed":
        result = [reg.read(p) for p in P("data/installed").glob("*.json")]
    elif c in ["install", "uninstall", "info", "compare"]:
        found = [x for x in rows if x["id"] in o.args]
        if len(found) != len(o.args) or not found:
            a.error("请指定有效 ID")
        if c in ["install", "uninstall"]:
            if not o.dest or len(found) != 1:
                a.error("需一个 ID 和 --dest")
            result = manage(found[0], o.dest, c, o.dry_run)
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
