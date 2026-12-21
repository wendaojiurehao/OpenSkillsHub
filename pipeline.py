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


def license_evidence(z, f, names):
    folder = f.rsplit("/", 1)[0]
    while folder:
        paths = [
            folder + "/" + n
            for n in (
                "LICENSE",
                "LICENSE.md",
                "LICENSE.txt",
                "LICENSE-MIT",
                "LICENSE-APACHE",
                "license.txt",
            )
            if folder + "/" + n in names
        ]
        if paths:
            ids = set()
            for path in paths:
                if z.getinfo(path).file_size > 100000:
                    continue
                t = " ".join(z.read(path).decode("utf8", "ignore").lower().split())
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
