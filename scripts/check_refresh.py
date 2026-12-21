"""Reject incomplete or out-of-scope staged catalog updates before publication."""

import json
import re
import subprocess
from pathlib import Path

import yaml


def git(*args):
    return subprocess.check_output(["git", *args]).decode("utf8")


def check_file(path):
    if path in {
        "catalog/index.json",
        "catalog/repositories.json",
        "reports/latest.json",
        "THIRD_PARTY_NOTICES.md",
        "rankings/documentation.md",
        "rankings/newest.md",
        "rankings/repositories.md",
        "README.md",
        "README_EN.md",
    } or re.fullmatch(
        r"categories/[0-9]+-[0-9]+\.md|reports/(daily/[0-9]{4}-[0-9]{2}-[0-9]{2}"
        r"|weekly/[0-9]{4}-W[0-9]{2}|monthly/[0-9]{4}-[0-9]{2})\.json",
        path,
    ):
        return
    raise ValueError(f"Unexpected catalog path: {path}")


def handwritten(text):
    parts = re.split(r"<!-- generated -->.*?<!-- /generated -->", text, flags=re.DOTALL)
    if len(parts) != 2:
        raise ValueError("Expected one generated README section")
    return parts


def check_snapshot(rows, previous, report, sources, archives, observation, stats):
    repos = {r["repository"] for r in rows}
    if (
        report["errors"]
        or report["pending"]
        or set(report["processed"]) != set(sources)
        or report["records"] != len(rows)
        or not repos
        or not repos.issubset(sources)
        or not {r["repository"] for r in previous}.issubset(repos)
    ):
        raise ValueError("Incomplete source refresh")
    if {r["id"]: r["package_hash"] for r in rows if r["local_path"]} != archives:
        raise ValueError("Archive set changed")
    current = stats.get(observation["day"], {})
    if (
        observation["failures"]
        or observation["ok"] != len(repos)
        or set(current) != repos
        or any(type(s.get("stargazers_count")) is not int for s in current.values())
    ):
        raise ValueError("Incomplete repository statistics")


def main():
    for path in git("diff", "--cached", "--no-renames", "--name-only", "-z").split("\0"):
        if not path:
            continue
        check_file(path)
        if not git("ls-files", "--stage", "--", path).startswith("100644 "):
            raise ValueError(f"Missing or non-regular file: {path}")
        if path in {"README.md", "README_EN.md"} and handwritten(
            git("show", "HEAD:" + path)
        ) != handwritten(git("show", ":" + path)):
            raise ValueError(f"Handwritten content changed: {path}")

    check_snapshot(
        json.loads(git("show", ":catalog/index.json")),
        json.loads(git("show", "HEAD:catalog/index.json")),
        json.loads(git("show", ":reports/latest.json")),
        yaml.safe_load(git("show", "HEAD:config/sources.yaml")),
        json.loads(git("show", "HEAD:config/archives.json")),
        json.loads(Path("data/last-observation.json").read_text(encoding="utf8")),
        json.loads(git("show", ":catalog/repositories.json")),
    )


if __name__ == "__main__":
    main()
