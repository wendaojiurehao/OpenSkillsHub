"""Daily public repository observations. No per-skill star attribution."""

from datetime import date
from pathlib import Path

import registry as reg


def observe(rows):
    snapshots = reg.read("catalog/repositories.json", {})
    today = str(date.today())
    current = {}
    failures = {}
    for source in sorted({r["repository"] for r in rows}):
        try:
            v = reg.get("https://api.github.com/repos/" + reg.repo(source))
            if v["private"] or type(v.get("stargazers_count")) is not int:
                raise ValueError("unusable public repository data")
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
            failures[source] = {
                "error": type(e).__name__,
                "status": getattr(e, "code", None),
            }
    reg.dump(
        "data/last-observation.json",
        {"day": today, "ok": len(current), "failures": failures},
    )
    if failures or not current:
        raise RuntimeError(
            "来源快照不完整，保留上次成功记录。详见 data/last-observation.json"
        )
    snapshots[today] = current
    reg.dump("catalog/repositories.json", snapshots)
    write_rankings(snapshots)
    return {"ok": len(current)}


def write_rankings(snapshots):
    days = sorted(snapshots)
    today = days[-1]
    current = snapshots[today]
    lines = [
        "# 来源仓库热度",
        "",
        "[技能目录](../README.md#分类导航) · [最近收录](newest.md) · [文档评分](documentation.md)",
        "",
        f"快照日期 **{today}**。Star 与 Fork 统计整个仓库。变化按同一来源最近一次有效观测计算，缺少基线时显示 —。",
        "",
        "| 来源仓库 | Star | 变化 | Fork | 状态 |",
        "|---|---:|---:|---:|---|",
    ]
    for s, x in sorted(
        current.items(), key=lambda item: -(item[1].get("stargazers_count") or 0)
    ):
        stars = x.get("stargazers_count")
        old = next(
            (
                prior["stargazers_count"]
                for day in reversed(days[:-1])
                if (prior := snapshots[day].get(s, {})).get("stargazers_count")
                is not None
                and prior.get("id") == x.get("id")
            ),
            None,
        )
        change = f"{stars - old:+,}" if old is not None and stars is not None else "—"
        status = x.get("error") or ("已归档" if x.get("archived") else "公开")

        def number(value):
            return f"{value:,}" if value is not None else "—"

        lines.append(
            f"|[{s}](https://github.com/{s})|{number(stars)}|{change}|{number(x.get('forks_count'))}|{status}|"
        )
    Path("rankings").mkdir(exist_ok=True)
    Path("rankings/repositories.md").write_text(
        "\n".join(lines) + "\n", encoding="utf8"
    )
