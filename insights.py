"""Immutable public repository observations. No per-skill star attribution."""

from collections import Counter
from datetime import date
from pathlib import Path

import registry as reg


def observe(rows):
    snapshots = reg.read("catalog/repositories.json", {})
    today = str(date.today())
    current = {}
    for source in sorted({r["repository"] for r in rows}):
        try:
            v = reg.get("https://api.github.com/repos/" + reg.repo(source))
            if v["private"]:
                continue
            current[source] = {
                k: v.get(k)
                for k in [
                    "id",
                    "full_name",
                    "stargazers_count",
                    "forks_count",
                    "archived",
                    "pushed_at",
                    "default_branch",
                ]
            }
        except (OSError, ValueError, KeyError) as e:
            current[source] = {"error": type(e).__name__}
    snapshots[today] = current
    reg.dump("catalog/repositories.json", snapshots)
    days = sorted(snapshots)
    previous = snapshots[days[-2]] if len(days) > 1 else {}
    lines = [
        "# 来源仓库热度 · " + today,
        "",
        "Star 和 Fork 属于整个仓库。变化相对上一次可用快照，缺失数据用 — 表示。",
        "",
        "|仓库|Star|变化|Fork|状态|",
        "|---|---:|---:|---:|---|",
    ]
    for s, x in sorted(
        current.items(), key=lambda item: -(item[1].get("stargazers_count") or 0)
    ):
        stars = x.get("stargazers_count")
        old = previous.get(s, {}).get("stargazers_count")
        change = f"{stars - old:+d}" if old is not None and stars is not None else "—"
        status = x.get("error") or ("已归档" if x.get("archived") else "公开")
        lines.append(
            f"|[{s}](https://github.com/{s})|{stars if stars is not None else '—'}|{change}|{x.get('forks_count', '—')}|{status}|"
        )
    Path("rankings").mkdir(exist_ok=True)
    Path("rankings/repositories.md").write_text(
        "\n".join(lines) + "\n", encoding="utf8"
    )
    return Counter("error" if "error" in r else "ok" for r in current.values())
