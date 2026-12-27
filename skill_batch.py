"""Preview-bound operations on explicitly selected, locally managed copies."""

import json
import re
from contextlib import ExitStack
from pathlib import Path

import lifecycle
import registry as reg


def _entry(uid, revision, digest, pin):
    if (
        not isinstance(uid, str)
        or not re.fullmatch("[0-9a-f]{16}", uid)
        or not isinstance(revision, str)
        or not re.fullmatch("[0-9a-f]{40}", revision)
        or not isinstance(digest, str)
        or not re.fullmatch("[0-9a-f]{64}", digest)
        or (pin is not None and pin != revision)
    ):
        raise ValueError("清单中的 ID、提交、哈希或版本锁无效")
    return {"id": uid, "revision": revision, "hash": digest, "pin": pin}


def export_manifest(dest):
    root = Path(dest).absolute()
    items = []
    for record in lifecycle.installed():
        target = Path(record["target"])
        if target.parent != root:
            continue
        if reg.fingerprint(lifecycle.contents(target)) != record["hash"]:
            raise ValueError(f"本机副本已修改：{target.name}")
        items.append(_entry(record["id"], record.get("revision"), record["hash"], record.get("pin")))
    if not items:
        raise ValueError("指定目录没有可导出的托管副本")
    if len(items) > 100 or len({x["id"] for x in items}) != len(items):
        raise ValueError("清单只支持最多 100 个不同的技能")
    return {"version": 1, "skills": sorted(items, key=lambda x: x["id"])}


def _unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("清单包含重复字段")
    return fields


def read_manifest(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(65537)
    if len(raw) > 65536:
        raise ValueError("清单超过 64 KiB")
    data = json.loads(raw, object_pairs_hook=_unique_fields)
    if (
        not isinstance(data, dict)
        or set(data) != {"version", "skills"}
        or type(data["version"]) is not int
        or data["version"] != 1
        or not isinstance(data["skills"], list)
    ):
        raise ValueError("不支持的安装清单")
    items = []
    for item in data["skills"]:
        if not isinstance(item, dict) or set(item) != {"id", "revision", "hash", "pin"}:
            raise ValueError("清单只允许 ID、提交、哈希和版本锁")
        items.append(_entry(item["id"], item["revision"], item["hash"], item["pin"]))
    if not 1 <= len(items) <= 100 or len({x["id"] for x in items}) != len(items):
        raise ValueError("清单只支持 1 到 100 个不同的技能")
    return items


def run(rows, dest, action, ids, load, *, manifest=None, confirm=None):
    if action not in {"install", "uninstall"} or not dest:
        raise ValueError("批量操作需要明确的操作和目标目录")
    items = None
    if manifest is not None:
        if action != "install" or ids:
            raise ValueError("清单仅用于批量安装，不可同时指定 ID")
        items = read_manifest(manifest)
        ids = [item["id"] for item in items]
    if not 1 <= len(ids) <= 100 or len(set(ids)) != len(ids):
        raise ValueError("请指定 1 到 100 个不同的技能 ID")
    by_id = {r["id"]: r for r in rows}
    pending = []
    targets = set()
    for i, uid in enumerate(ids):
        if uid not in by_id:
            raise ValueError(f"索引中没有此技能：{uid}")
        row = by_id[uid]
        pin = items[i]["pin"] if items is not None else None
        plan = lifecycle.change(row, dest, action, True, load, pin)
        target = Path(plan["target"])
        if target in targets:
            raise ValueError("批量操作中存在重复目标")
        targets.add(target)
        state = reg.read(lifecycle.record_path(target), {})
        if items is not None and items[i] != _entry(uid, plan["revision"], plan["hash"], pin):
            raise ValueError(f"当前归档与清单不一致：{uid}")
        pending.append({"id": uid, "pin": pin, "plan": plan, "state": state})

    token = reg.sha(json.dumps(pending, sort_keys=True).encode())
    if confirm is None:
        return {
            "preview": True,
            "confirm": token,
            "plans": [dict(x["plan"], id=x["id"]) for x in pending],
        }
    if confirm != token:
        raise ValueError("确认值与预览不一致，请核对目标和内容后重新预览")
    results = []
    # Restore earlier items in reverse order before cleaning their staging directories.
    with ExitStack() as staging, ExitStack() as undo:
        for item in pending:
            plan = lifecycle.change(
                by_id[item["id"]],
                dest,
                action,
                False,
                load,
                item["pin"],
                batch=(staging, undo),
                expected=item,
            )
            results.append(dict(plan, id=item["id"]))
        undo.pop_all()
    return {"preview": False, "plans": results}
