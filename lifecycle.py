"""Explicit install transactions. Never evaluate package contents."""

import os
import re
import tempfile
from pathlib import Path

import registry as reg

AGENTS = ("codex", "claude", "cursor", "gemini", "copilot", "openclaw")


def destination(agent, scope="project"):
    if agent not in AGENTS:
        raise ValueError("unknown agent")
    root = Path.home() if scope == "user" else Path.cwd()
    if agent == "claude":
        base = (
            Path(os.environ.get("CLAUDE_CONFIG_DIR", root / ".claude"))
            if scope == "user"
            else root / ".claude"
        )
    elif agent == "cursor":
        base = root / ".cursor"
    elif agent == "openclaw" and scope == "user":
        base = root / ".openclaw"
    else:
        base = root / ".agents"
    return base / "skills"


def installed():
    return [reg.read(p) for p in sorted(Path("data/installed").glob("*.json"))]


def contents(folder):
    if (
        folder.resolve() != folder
        or not folder.is_dir()
        or any(x.is_symlink() or not x.is_file() for x in folder.iterdir())
    ):
        raise ValueError("unsafe install tree")
    return {x.name: x.read_bytes() for x in folder.iterdir()}


def change(row, dest, cmd, preview, load, pin=None):
    name = row["name"]
    if not re.fullmatch("[a-z0-9-]+", name) or not reg.safe(name):
        raise ValueError("unsafe name")
    root = Path(dest).absolute()
    if root.resolve() != root:
        raise ValueError("unsafe path")
    target = root / name
    key = reg.sha(str(target).encode())
    record = Path("data/installed") / (key + ".json")
    state = reg.read(record, {})
    if cmd == "install" and (target.exists() or target.is_symlink() or state):
        raise FileExistsError(target)
    if cmd != "install" and (
        state.get("id") != row["id"]
        or state.get("target") != str(target)
        or reg.fingerprint(contents(target)) != state["hash"]
    ):
        raise ValueError("目录未托管或已修改")
    history = state.get("history", [])[:]
    if cmd == "rollback":
        if not history:
            raise ValueError("没有历史版本")
        prior = history.pop()
        snapshot = root.parent / (".skillhub-backups-" + key) / prior["hash"]
        files = contents(snapshot)
        if reg.fingerprint(files) != prior["hash"]:
            raise ValueError("backup mismatch")
        revision = prior.get("revision")
    else:
        files = {} if cmd == "uninstall" else load(row)
        revision = row["commit_sha"]
    if pin and pin != revision:
        raise ValueError("commit mismatch")
    if cmd == "update" and state.get("pin") and not pin and revision != state["pin"]:
        raise ValueError("version locked")
    digest = reg.fingerprint(files)
    plan = {
        "action": cmd,
        "target": str(target),
        "dependency_files": row.get("dependency_files", []),
        "files": sorted(files or contents(target)),
        "source": row["source_url"],
        "revision": revision,
        "hash": digest,
        "preview": preview,
        "status": row["security_status"],
        "license": row["license"],
    }
    if preview or (cmd == "update" and digest == state["hash"]):
        return plan
    root.mkdir(parents=True, exist_ok=True)
    backups = root.parent / (".skillhub-backups-" + key)
    if backups.resolve() != backups:
        raise ValueError("unsafe backup path")
    with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
        stage = Path(tmp) / "incoming"
        stage.mkdir()
        for filename, b in files.items():
            if not reg.safe(filename) or "/" in filename:
                raise ValueError("unsafe path")
            (stage / filename).write_bytes(b)
        old = Path(tmp) / "outgoing"
        if state:
            backups.mkdir(exist_ok=True)
            snapshot = backups / state["hash"]
            if not snapshot.exists():
                copy = Path(tmp) / "backup"
                copy.mkdir()
                for k, b in contents(target).items():
                    (copy / k).write_bytes(b)
                copy.rename(snapshot)
            if reg.fingerprint(contents(snapshot)) != state["hash"]:
                raise ValueError("backup mismatch")
            if cmd == "update":
                history.append(
                    {"hash": state["hash"], "revision": state.get("revision")}
                )
            target.rename(old)
        try:
            if cmd == "uninstall":
                record.unlink()
            else:
                stage.rename(target)
                reg.dump(
                    record,
                    {
                        "id": row["id"],
                        "target": str(target),
                        "hash": digest,
                        "revision": revision,
                        "pin": pin,
                        "history": history,
                    },
                )
        except (OSError, ValueError):
            if not stage.exists():
                target.rename(stage)
            if old.exists():
                old.rename(target)
            raise
    return plan
