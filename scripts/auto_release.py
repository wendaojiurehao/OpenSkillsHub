"""Plan patch releases from a checked main tree; never import project code."""

import argparse
import re
import subprocess
import tomllib
from datetime import UTC, datetime
from pathlib import Path


def version(value):
    if not re.fullmatch(r"(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*)){2}", value):
        raise ValueError(f"Invalid release version: {value}")
    return tuple(map(int, value.split(".")))


def ships(path):
    # Catalog refreshes and release tooling alone must not create releases.
    return (
        ("/" not in path and path.endswith(".py"))
        or path.startswith("web/")
        or path in {"pyproject.toml", "requirements.txt", "scripts/build_pages.py"}
    )


def plan(current, latest, paths):
    major, minor, patch = version(current)
    if version(current) < version(latest):
        raise ValueError("Version behind published release")
    if current != latest:
        return "publish", current
    if any(map(ships, paths)):
        return "bump", f"{major}.{minor}.{patch + 1}"
    return "skip", current


def replacements(current, target, day):
    files = {}
    for path, before, after in (
        ("pyproject.toml", f'version="{current}"', f'version="{target}"'),
        ("services.py", f'"version": "{current}"', f'"version": "{target}"'),
    ):
        text = Path(path).read_text(encoding="utf8")
        if text.count(before) != 1:
            raise ValueError(f"Unexpected version marker in {path}")
        files[path] = text.replace(before, after)
    log = Path("CHANGELOG.md").read_text(encoding="utf8")
    marker = f"## {current} · "
    if log.count(marker) != 1 or f"## {target} " in log:
        raise ValueError("Unexpected changelog structure")
    section = (
        f"## {target} · {day}\n\n"
        f"- [查看自 v{current} 以来的代码变更]"
        f"(https://github.com/wendaojiurehao/OpenSkillsHub/compare/v{current}...v{target})\n\n"
    )
    files["CHANGELOG.md"] = log.replace(marker, section + marker)
    return files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("tag")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    latest = args.tag.removeprefix("v")
    version(latest)
    if args.tag != "v" + latest:
        parser.error("Expected a vX.Y.Z tag")
    ref = "refs/tags/" + args.tag
    subprocess.run(["git", "merge-base", "--is-ancestor", ref, "HEAD"], check=True)
    paths = subprocess.check_output(
        ["git", "diff", "--name-only", "--no-renames", "-z", ref, "HEAD"]
    ).decode().split("\0")
    current = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf8"))["project"]["version"]
    action, target = plan(current, latest, paths)
    if args.write and action == "bump":
        for path, text in replacements(current, target, datetime.now(UTC).date()).items():
            Path(path).write_text(text, encoding="utf8", newline="\n")
    print(f"action={action}\nversion={target}")


if __name__ == "__main__":
    main()
