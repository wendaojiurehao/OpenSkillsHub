"""Reject incomplete or out-of-scope staged catalog updates before publication."""

import json
import re
import subprocess
from pathlib import Path

import yaml

import intake


def git(*args):
    return subprocess.check_output(["git", *args]).decode("utf8")


def check_file(path):
    if path in {
        "catalog/index.json",
        "catalog/repositories.json",
        "reports/latest.json",
        "reports/intake.json",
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


def check_admissions(rows, previous, sources, audit):
    old = {r["id"]: r for r in previous}
    dynamic = {r["repository"] for r in rows} - set(sources)
    reviewed = {entry["repository"] for entry in audit["reviewed"]}
    if dynamic != set(audit["rotation"]) or len(reviewed) > 33:
        raise ValueError("Unexpected automatic sources")
    if audit["new"] != len({r["id"] for r in rows} - old.keys()):
        raise ValueError("Inconsistent admission count")
    for r in rows:
        prior = old.get(r["id"])
        external = r["repository"] in dynamic
        changed = not prior or prior["package_hash"] != r["package_hash"]
        if (external or changed or (prior and prior.get("auto_indexed"))) and (
            not r.get("auto_indexed") or intake.rejection(r)
        ):
            raise ValueError("Unapproved automatic skill")
        if changed or (external and prior["commit_sha"] != r["commit_sha"]):
            if external and r["repository"] not in reviewed:
                raise ValueError("Unreviewed repository")
            if audit["admitted"].get(r["id"]) != [r["repository"], r["commit_sha"], r["package_hash"]]:
                raise ValueError("Missing admission evidence")
    return dynamic


def check_snapshot(rows, previous, report, sources, archives, observation, stats, audit=None):
    repos = {r["repository"] for r in rows}
    dynamic = check_admissions(rows, previous, sources, audit) if audit is not None else set()
    if (
        report["errors"]
        or report["pending"]
        or set(report["processed"]) != set(sources)
        or report["records"] != len(rows)
        or not repos
        or not repos.issubset(set(sources) | dynamic)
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
        json.loads(git("show", ":reports/intake.json")),
    )


if __name__ == "__main__":
    main()
