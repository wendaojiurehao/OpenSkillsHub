import hashlib
import json
import os
import re
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import yaml

P = Path


def now():
    return datetime.now(UTC).isoformat(timespec="seconds")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def dump(path, obj):
    p = P(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_suffix(p.suffix + ".tmp")
    t.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    t.replace(p)


def read(path, default=None):
    return (
        json.loads(P(path).read_text(encoding="utf8")) if P(path).exists() else default
    )


def config(name):
    return yaml.safe_load(P("config/" + name + ".yaml").read_text(encoding="utf8"))


def repo(s):
    s = s.removeprefix("https://github.com/").rstrip("/").removesuffix(".git")
    if not re.fullmatch(r"[\w-]+/[\w-][\w.-]*", s, re.ASCII):
        raise ValueError("Invalid owner/repo")
    return s


def cache(s):
    return P("data/cache") / (repo(s).replace("/", "_") + ".zip")


def get(url, save=None, *, max_bytes=300_000_000):
    headers = {"User-Agent": "OpenSkillsHub"}
    if os.getenv("GITHUB_TOKEN") and url.startswith("https://api.github.com/"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    for i in range(3):
        try:
            with urllib.request.urlopen(
                urllib.request.Request(url, headers=headers), timeout=60
            ) as r:
                if not save:
                    return json.load(r)
                save.parent.mkdir(parents=True, exist_ok=True)
                tmp = save.with_suffix(".part")
                with tmp.open("wb") as out:
                    while b := r.read(1048576):
                        if out.tell() + len(b) > max_bytes:
                            raise ValueError("download limit")
                        out.write(b)
                with zipfile.ZipFile(tmp) as z:
                    if not re.fullmatch(rb"[a-f0-9]{40}", z.comment):
                        raise ValueError("no commit")
                tmp.replace(save)
                return
        except OSError as e:
            if (
                isinstance(e, urllib.error.HTTPError)
                and i < 2
                and (
                    e.code == 429
                    or (e.code == 403 and e.headers.get("X-RateLimit-Remaining") == "0")
                )
            ):
                retry = e.headers.get("Retry-After", "")
                reset = e.headers.get("X-RateLimit-Reset", "")
                delay = (
                    int(retry)
                    if retry.isdigit()
                    else int(reset) - int(time.time()) + 1
                    if reset.isdigit()
                    else 60 * (i + 1)
                )
                if delay > 120:
                    raise
                time.sleep(max(1, delay))
                continue
            if i == 2 or getattr(e, "code", 500) < 500:
                raise
            time.sleep(2**i)


def sync(s, *, force=False):
    p = cache(s)
    if s == "obra/superpowers":
        approved = "522986dabe61efd8bee711a6ffe30df679cf6195"
        if not force and p.exists() and zipfile.is_zipfile(p):
            with zipfile.ZipFile(p) as z:
                if z.comment.decode() == approved:
                    return
        return get("https://codeload.github.com/" + s + "/zip/" + approved, p)
    if not force and p.exists() and zipfile.is_zipfile(p):
        with zipfile.ZipFile(p) as z:
            old = z.comment.decode()
        if get("https://api.github.com/repos/" + s + "/commits/HEAD")["sha"] == old:
            return
    get("https://codeload.github.com/" + s + "/zip/HEAD", p)


def safe(path):
    return all(
        part
        and part not in (".", "..")
        and not re.search(
            r"[\\:\x00-\x1f]|[. ]$|^(con|prn|aux|nul|com\d|lpt\d)(\.|$)",
            part,
            re.IGNORECASE,
        )
        for part in path.split("/")
    )


def parse(b):
    t = b.decode("utf-8-sig").replace("\r\n", "\n")
    m = re.match(r"^---[ \t]*\n(.{1,32000}?)\n---[ \t]*(?:\n|$)", t, re.DOTALL)
    if not m:
        raise ValueError("frontmatter")
    if any(isinstance(x, yaml.tokens.AliasToken) for x in yaml.scan(m[1])):
        raise ValueError("alias")
    d = yaml.safe_load(m[1])
    if not isinstance(d, dict) or not all(
        isinstance(d.get(k), str) and d[k].strip() for k in ["name", "description"]
    ):
        raise ValueError("name/description")
    return d["name"].strip(), " ".join(d["description"].split()), t[m.end() :]


rules = {
    "shell pipe": r"(curl|wget).{1,200}\|\s*(ba)?sh",
    "keys": r"\.ssh[/\\]|BEGIN (RSA |OPENSSH )?PRIVATE KEY",
    "override": r"ignore (all )?(previous|prior) instructions",
    "deletion": r"rm\s+-[rf]{2}\s",
    "remote code": r"Invoke-Expression|eval\(",
}


def scan(files):
    findings = []
    for path, b in files.items():
        for i, line in enumerate(b.decode("utf8", "ignore").splitlines(), 1):
            for k, v in rules.items():
                if re.search(v, line, re.IGNORECASE):
                    findings.append([path, i, k])
                if len(findings) >= 30:
                    return findings
    return findings


def fingerprint(files):
    return sha(json.dumps(sorted((p, sha(b)) for p, b in files.items())).encode())


def collect(s, old, errors, *, candidate=None):
    cats = config("categories")
    rows = []
    with zipfile.ZipFile(candidate or cache(s)) as z:
        rev = z.comment.decode()
        if not re.fullmatch("[a-f0-9]{40}", rev):
            raise ValueError("missing SHA")
        names = z.namelist()
        paths = set(names)
        if candidate and (
            len(names) > 6000
            or len(names) != len(paths)
            or sum(a.file_size for a in z.infolist()) > 64_000_000
            or sum(f.endswith("/SKILL.md") for f in names) > 150
        ):
            raise ValueError("candidate archive limit")
        budget = 64_000_000
        import pipeline

        licenses = pipeline.license_paths(names)
        for f in names:
            if not f.endswith("/SKILL.md"):
                continue
            path = f.split("/", 1)[1]
            if not safe(path) or re.search(
                r"(^|/)(tests?|fixtures?|templates?|\.automations)(/|$)",
                path,
                re.IGNORECASE,
            ):
                continue
            prefix = f[:-8]
            uid = sha((s.lower() + "/" + path).encode())[:16]
            try:
                entries = [
                    a
                    for a in z.infolist()
                    if a.filename.startswith(prefix) and not a.is_dir()
                ]
                if candidate:
                    budget -= sum(a.file_size for a in entries)
                    if budget < 0:
                        raise ValueError("candidate scan limit")
                if (
                    sum(a.file_size for a in entries) > 32_000_000
                    or len(entries) > 1000
                ):
                    raise ValueError("package limit")
                seen = set()
                files = {}
                for a in entries:
                    key = a.filename[len(prefix) :]
                    if (
                        not safe(key)
                        or key.casefold() in seen
                        or (a.external_attr >> 28) == 10
                    ):
                        raise ValueError("unsafe path")
                    seen.add(key.casefold())
                    files[key] = z.read(a)
                name, desc, body = parse(files["SKILL.md"])
                tags = [
                    k for k, v in cats.items() if re.search(v, name, re.IGNORECASE)
                ] or ["其他与待分类"]
                if tags == ["其他与待分类"]:
                    fallback = {
                        "microsoft/skills": "DevOps 与云计算",
                        "trailofbits/skills": "网络与信息安全",
                        "K-Dense-AI/claude-scientific-skills": "学术研究",
                        "stripe/ai": "MCP 与工具集成",
                        "cloudflare/skills": "DevOps 与云计算",
                        "huggingface/skills": "AI 与机器学习",
                        "expo/skills": "前端开发",
                    }
                    if s in fallback:
                        tags = [fallback[s]]
                    elif s in [
                        "github/awesome-copilot",
                        "getsentry/skills",
                        "obra/superpowers",
                    ]:
                        tags = ["编程与软件开发"]
                hits = scan(files)
                h = fingerprint(files)
                base = "https://github.com/" + s
                archive = None
                license = "unknown"
                if (
                    s == "obra/superpowers"
                    and rev == "522986dabe61efd8bee711a6ffe30df679cf6195"
                ):
                    license = "MIT"
                    approved = read("config/archives.json", {}).get(uid)
                    if not hits and approved == h:
                        archive = "skills/community/obra/" + uid
                marks = {
                    "description": min(30, len(desc) // 5),
                    "sections": 20 if "## " in body else 0,
                    "code_blocks": 20 if "~~~" in body or chr(96) * 3 in body else 0,
                    "examples": 15 if "example" in body.lower() else 0,
                    "license": 15 if license == "MIT" else 0,
                }
                rows.append(
                    {
                        "id": uid,
                        "name": name,
                        "description": desc,
                        "author": s.split("/")[0],
                        "repository": s,
                        "source_path": path,
                        "source_url": base
                        + "/blob/"
                        + rev
                        + "/"
                        + urllib.parse.quote(path),
                        "commit_sha": rev,
                        "license": license,
                        "license_evidence": pipeline.find_license(z, f, licenses),
                        "dependency_files": sorted(
                            k
                            for k in files
                            if k.rsplit("/", 1)[-1]
                            in (
                                "requirements.txt",
                                "pyproject.toml",
                                "package.json",
                                "Cargo.toml",
                                "go.mod",
                                "environment.yml",
                            )
                        ),
                        "file_count": len(files),
                        "local_path": archive,
                        "content_hash": sha(files["SKILL.md"]),
                        "package_hash": h,
                        "categories": tags,
                        "primary_category": tags[0],
                        "security_status": "REVIEW_REQUIRED" if hits else "UNREVIEWED",
                        "findings": hits,
                        "score_evidence": marks,
                        "documentation_score": sum(marks.values()),
                        "first_seen_at": old.get(uid, {}).get("first_seen_at", now()),
                        "duplicate_of": None,
                    }
                )
                previous = old.get(uid, {})
                if previous.get("auto_indexed") and previous["package_hash"] == h and not hits:
                    rows[-1]["auto_indexed"] = True
            except (ValueError, KeyError, yaml.YAMLError, RecursionError) as e:
                errors.append([s, path, type(e).__name__])
    return rows


def database(rows):
    P("data").mkdir(exist_ok=True)
    with sqlite3.connect("data/index.db") as db:
        db.execute("drop table if exists skills")
        db.execute(
            "create virtual table skills using fts5(id,name,description,categories)"
        )
        db.executemany(
            "insert into skills values(?,?,?,?)",
            [
                (r["id"], r["name"], r["description"], " ".join(r["categories"]))
                for r in rows
            ],
        )


def build(sources, *, validator=None, review=None):
    old = {r["id"]: r for r in read("catalog/index.json", [])}
    rows = []
    errors = []
    processed = []
    for s in sorted(sources):
        if not cache(s).exists():
            continue
        try:
            rows.extend(collect(s, old, errors))
            processed.append(s)
        except (OSError, ValueError, zipfile.BadZipFile) as e:
            errors.append([s, "", type(e).__name__])
    rows.extend(
        r
        for r in old.values()
        if r["repository"] not in processed
        or any(x[:2] == [r["repository"], r["source_path"]] for x in errors)
    )
    if review:
        rows = review(rows, old)
    zh = config("zh") if P("config/zh.yaml").exists() else {}
    seen = {}
    for r in rows:
        r["description_zh"] = zh.get(r["name"])
        if (
            not r["description_zh"]
            and r["repository"] == "ComposioHQ/awesome-claude-skills"
            and r["name"].endswith("-automation")
        ):
            r["description_zh"] = (
                "通过 Composio 自动处理 " + r["name"][:-11].strip("-") + " 相关操作"
            )
        r["duplicate_of"] = seen.get(r["package_hash"])
        seen.setdefault(r["package_hash"], r["id"])
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("id collision")
    import pipeline

    pipeline.translate(rows)
    if validator is not None:
        validator(rows)
    database(rows)
    dump("catalog/index.json", rows)
    report = {
        "time": now(),
        "processed": processed,
        "pending": sorted(set(sources) - set(processed)),
        "records": len(rows),
        "unique": len(seen),
        "new": sum(r["id"] not in old for r in rows),
        "updated": sum(
            r["id"] in old and old[r["id"]]["package_hash"] != r["package_hash"]
            for r in rows
        ),
        "archived": sum(bool(r["local_path"]) for r in rows),
        "review": sum(bool(r["findings"]) for r in rows),
        "errors": errors,
    }
    dump("reports/latest.json", report)
    dump("data/history/" + now().replace(":", "-") + ".json", report)
    return report
