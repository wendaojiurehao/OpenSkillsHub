"""Optional loopback-only management endpoint with preview-bound confirmations."""

import json
import secrets
import threading
import time
from pathlib import Path

from lifecycle import installed
from registry import read


class Manager:
    def __init__(self, dest):
        self.dest = dest
        self.lock = threading.Lock()
        self.token = secrets.token_urlsafe()
        self.pending = {}

    def status(self):
        return {
            "token": self.token if self.dest else None,
            "installed": [
                {
                    "id": x["id"],
                    "revision": x.get("revision"),
                    "history": len(x.get("history", [])),
                }
                for x in (installed() if self.dest else [])
                if Path(x["target"]).parent == Path(self.dest).absolute()
            ],
        }

    def apply(self, payload, token):
        from skillhub import manage

        if not self.dest or not secrets.compare_digest(token, self.token):
            raise ValueError("未启用管理或令牌无效")
        with self.lock:
            row = next(
                (r for r in read("catalog/index.json") if r["id"] == payload.get("id")),
                None,
            )
            cmd = payload.get("action")
            if not row or cmd not in ("install", "update", "rollback", "uninstall"):
                raise ValueError("无效操作")
            plan = manage(row, self.dest, cmd, True)
            now = time.monotonic()
            self.pending = {k: v for k, v in self.pending.items() if now < v[0]}
            nonce = payload.get("confirm")
            if not nonce:
                key = secrets.token_urlsafe()
                self.pending[key] = (now + 90, plan)
                return dict(plan, confirm=key)
            if self.pending.pop(nonce, (None, None))[1] != plan:
                raise ValueError("预览已失效")
            return manage(row, self.dest, cmd, False)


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
