"""Public source discovery and release evidence."""

import csv
import json
import re
import urllib.parse
from collections import Counter
from datetime import date

import registry as reg


def discover(mode, query, resume, limit, sources, *, cursors=None):
    state = reg.read("data/search.json", {}) if cursors is None else cursors
    key = mode + ":" + query
    page = (
        state.get(key, state.get(query, 1) if mode == "repositories" else 1)
        if resume
        else 1
    )
    params = {"page": page, "per_page": 100}
    if mode == "events":
        endpoint = "events"
    else:
        endpoint = "search/" + mode
        params["q"] = (
            (query + " filename:SKILL.md is:public").strip()
            if mode == "code"
            else query or "topic:agent-skills"
        )
    data = reg.get(
        "https://api.github.com/" + endpoint + "?" + urllib.parse.urlencode(params)
    )
    if mode == "events":
        items = [
            x["repo"]["name"]
            for x in data
            if x["type"] in ("CreateEvent", "PushEvent")
            and "skill" in x["repo"]["name"].lower()
        ]
    else:
        items = [
            v["full_name"]
            for x in data["items"]
            if not (v := x.get("repository", x)).get("private")
            and v.get("visibility", "public") == "public"
        ]
    seen = {s.lower() for s in sources}
    found = []
    for item in items:
        try:
            name = reg.repo(item)
        except ValueError:
            continue
        if name == item and name.lower() not in seen:
            found.append(name)
            seen.add(name.lower())
    state[key] = (
        1
        if not data
        or (
            isinstance(data, dict)
            and page * 100 >= min(data.get("total_count", 1000), 1000)
        )
        or (mode == "events" and page >= 3)
        else page + 1
    )
    if cursors is None:
        found.sort()
        queue = reg.read("data/queue.json", [])
        reg.dump("data/queue.json", list(dict.fromkeys(queue + found)))
        reg.dump(f"data/candidates/{reg.sha(key.encode())[:10]}-{page}.json", found)
        reg.dump("data/search.json", state)
    return found[:limit]


# Exact notices reviewed at pinned upstream revisions (docs/review.md).
# These hints must not expand the set of automatically admitted sources.
REVIEWED_NOTICES = {
    "7abe19ec9bb73b36141b999b861d24ad855e808bafe0f81e84cce28556f6c297": "CC-BY-SA-4.0",
    "79f6d8f5b427252fa3b1c11ecdbdb6bf610b944f7530b4de78f770f38741cfaa": "LicenseRef-Anthropic-Terms",
    "36bdad8e8a43a282ba3a5af4ac022d8b117c5826b8b473fe6a32622e83856ae3": "LicenseRef-Figma-Developer-Terms",
    "6498709ced00a7f52d527da0af674d5c83ac4f6364e2197ecdc0057834f6151a": "Apache-2.0",
    "de2ac0c423151b1c93e6f34ec501c169996de6673980d5481348240571980744": "Apache-2.0",
    "0fc858d87f467971ee612fc183896257a1c160a1610a443896b33ae4d2a44ef7": "LicenseRef-OWASP-References",
}


def license_paths(names):
    folders = {}
    for path in names:
        folder, _, filename = path.rpartition("/")
        if re.fullmatch(r"licen[cs]e(?:\.md|\.txt|-mit|-apache)?|copying(?:\.md|\.txt)?",
                        filename, re.IGNORECASE | re.ASCII):
            folders.setdefault(folder, []).append(path)
    return folders


def license_evidence(z, f, names):
    return find_license(z, f, license_paths(names))


def find_license(z, f, folders):
    folder = f.rsplit("/", 1)[0]
    while folder:
        paths = sorted(folders.get(folder, ()))
        if paths:
            ids = set()
            for path in paths:
                if z.getinfo(path).file_size > 100000:
                    continue
                content = z.read(path)
                digest = reg.sha(content)
                if len(paths) == 1 and digest in REVIEWED_NOTICES:
                    return {
                        "paths": [path.split("/", 1)[1]],
                        "candidate": REVIEWED_NOTICES[digest],
                        "notice_sha256": digest,
                    }
                t = " ".join(content.decode("utf8", "ignore").lower().split())
                for name, terms in [
                    (
                        "MIT",
                        (
                            "permission is hereby granted, free of charge",
                            "the software is provided",
                            "without warranty",
                        ),
                    ),
                    (
                        "Apache-2.0",
                        ("apache license", "version 2.0", "terms and conditions"),
                    ),
                    ("AGPL-3.0", ("gnu affero general public license", "version 3")),
                    ("GPL-3.0", ("gnu general public license version 3",)),
                    ("BSD-3-Clause", ("redistribution and use", "neither the name")),
                    ("MPL-2.0", ("mozilla public license version 2.0",)),
                ]:
                    if all(term in t for term in terms):
                        ids.add(name)
            return {
                "paths": [x.split("/", 1)[1] for x in paths],
                "candidate": next(iter(ids))
                if len(ids) == 1 and len(paths) == 1
                else "unknown",
            }
        folder = folder.rpartition("/")[0]
    return {"paths": [], "candidate": "unknown"}


def report(rows, period):
    today = date.today()
    stamp = today.strftime(
        "%G-W%V"
        if period == "weekly"
        else "%Y-%m"
        if period == "monthly"
        else "%Y-%m-%d"
    )
    summary = {
        "date": str(today),
        "records": len(rows),
        "unique": len({r["package_hash"] for r in rows}),
        "repositories": len({r["repository"] for r in rows}),
        "review": [r["id"] for r in rows if r["findings"]],
        "license_hints": Counter(
            r.get("license_evidence", {}).get("candidate", "unknown") for r in rows
        ),
        "translated": sum(bool(r.get("translation_zh")) for r in rows),
        "categories": Counter(r["primary_category"] for r in rows),
        "archived": sum(bool(r["local_path"]) for r in rows),
    }
    reg.dump(f"reports/{period}/{stamp}.json", summary)
    return summary


def export(rows, fmt):
    if fmt == "json":
        return json.dumps(rows, ensure_ascii=False, indent=2)
    if fmt == "jsonl":
        return "\n".join(json.dumps(r, ensure_ascii=False) for r in rows)
    keys = [
        "id",
        "name",
        "description",
        "description_zh",
        "primary_category",
        "source_url",
        "security_status",
    ]
    import io

    s = io.StringIO()
    w = csv.writer(s, lineterminator="\n")
    w.writerow(keys)
    for r in rows:
        vals = [str(r.get(k) or "") for k in keys]
        w.writerow(["'" + v if re.match(r"^\s*[=+@-]", v) else v for v in vals])
    return s.getvalue().rstrip()


def translate(rows):
    translations = reg.read("catalog/zh.json", {})
    for r in rows:
        r["translation_zh"] = translations.get(reg.sha(r["description"].encode()))
        if not r.get("description_zh"):
            r["description_zh"] = r["translation_zh"]
    return rows
