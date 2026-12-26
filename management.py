"""Optional loopback-only management endpoint with preview-bound confirmations."""

import json
import secrets
import threading
import time
from pathlib import Path

from lifecycle import installed
from registry import read

STATES = ("same", "different", "locked", "unknown")


def _summary():
    return {state: 0 for state in STATES} | {"total": 0}


def _catalog():
    """Return current index rows, or None when the index is unavailable."""
    try:
        rows = read("catalog/index.json")
    except (OSError, ValueError):
        return None
    return rows if isinstance(rows, list) else None


def _compare(record, revisions, index_available):
    revision = record.get("revision") or None
    pin = record.get("pin") or None
    catalog = revisions.get(record["id"]) or None
    if not index_available:
        state, reason = "unknown", "missing_index"
    elif record["id"] not in revisions or not catalog:
        state, reason = "unknown", "missing_entry"
    elif not revision:
        state, reason = "unknown", "missing_revision"
    elif pin:
        state, reason = "locked", "pinned"
    elif revision == catalog:
        state, reason = "same", None
    else:
        state, reason = "different", None
    return {
        "id": record["id"],
        "revision": revision,
        "pin": pin,
        "catalog": catalog,
        "state": state,
        "reason": reason,
        "history": len(record.get("history", [])),
    }


class Manager:
    def __init__(self, dest):
        self.dest = dest
        self.lock = threading.Lock()
        self.token = secrets.token_urlsafe()
        self.pending = {}

    def status(self):
        if not self.dest:
            return {
                "token": None,
                "installed": [],
                "summary": _summary(),
                "index_available": False,
            }
        rows = _catalog()
        index_available = rows is not None
        revisions = {
            row.get("id"): row.get("commit_sha")
            for row in (rows or [])
            if isinstance(row, dict) and row.get("id")
        }
        summary = _summary()
        items = []
        for record in installed():
            if Path(record["target"]).parent != Path(self.dest).absolute():
                continue
            item = _compare(record, revisions, index_available)
            summary[item["state"]] += 1
            summary["total"] += 1
            items.append(item)
        return {
            "token": self.token,
            "installed": items,
            "summary": summary,
            "index_available": index_available,
        }

    def apply(self, payload, token):
        if not self.dest or not secrets.compare_digest(token, self.token):
            raise ValueError("未启用管理或令牌无效")
        from skillhub import manage

        with self.lock:
            rows = _catalog()
            cmd = payload.get("action")
            if cmd not in ("install", "update", "rollback", "uninstall"):
                raise ValueError("无效操作")
            row = next(
                (
                    r
                    for r in (rows or [])
                    if isinstance(r, dict) and r.get("id") == payload.get("id")
                ),
                None,
            )
            if not row and cmd in ("uninstall", "rollback"):
                record = next(
                    (
                        x
                        for x in installed()
                        if x.get("id") == payload.get("id")
                        and x.get("target")
                        and Path(x["target"]).parent == Path(self.dest).absolute()
                    ),
                    None,
                )
                if record:
                    row = {
                        "id": record["id"],
                        "name": Path(record["target"]).name,
                        "commit_sha": record.get("revision") or "",
                        "source_url": "",
                        "security_status": "UNREVIEWED",
                        "license": "unknown",
                        "dependency_files": [],
                    }
            if not row:
                if rows is None:
                    raise ValueError("当前缺少技能索引，无法预览操作")
                raise ValueError("无效操作")

            def run(preview):
                try:
                    return manage(row, self.dest, cmd, preview)
                except ValueError as error:
                    if str(error) == "version locked":
                        raise ValueError(
                            "版本已锁定，网页不会自动切换锁定版本；"
                            "请在命令行使用 --pin 指定新的固定提交"
                        ) from error
                    raise

            plan = run(True)
            now = time.monotonic()
            self.pending = {k: v for k, v in self.pending.items() if now < v[0]}
            nonce = payload.get("confirm")
            if not nonce:
                key = secrets.token_urlsafe()
                self.pending[key] = (now + 90, plan)
                return dict(plan, confirm=key)
            if self.pending.pop(nonce, (None, None))[1] != plan:
                raise ValueError("预览已失效")
            return run(False)


def endpoint(handler, manager):
    host = "127.0.0.1:" + str(handler.server.server_port)
    if handler.headers.get("Host") != host or handler.path != "/api/manage":
        return handler.send_error(403)
    if handler.command == "GET":
        result = manager.status()
    else:
        if (
            handler.headers.get("Origin") != "http://" + host
            or handler.headers.get("Content-Type") != "application/json"
        ):
            return handler.send_error(403)
        try:
            n = int(handler.headers.get("Content-Length", "0"))
            if n < 1 or n > 4096:
                raise ValueError("invalid size")
            result = manager.apply(
                json.loads(handler.rfile.read(n)),
                handler.headers.get("X-Hub-Token", ""),
            )
        except (OSError, TypeError, ValueError, AttributeError) as e:
            result = {"error": str(e)}
    handler.send_response(200)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(json.dumps(result).encode())
