import pytest

import management


def record(rid="a", revision="v1", pin=None, history=0, target=None):
    return {
        "id": rid,
        "target": str(target or ("managed/" + rid)),
        "revision": revision,
        "pin": pin,
        "history": [{"hash": str(i)} for i in range(history)],
    }


def index(*rows):
    return [{"id": rid, "commit_sha": sha} for rid, sha in rows]


def test_status_distinguishes_version_states(tmp_path, monkeypatch):
    dest = tmp_path / "managed"
    records = [
        record("same", "v1", target=dest / "same"),
        record("diff", "v1", target=dest / "diff"),
        record("lock", "v1", pin="v1", target=dest / "lock"),
        record("lockdiff", "v1", pin="v1", target=dest / "lockdiff"),
        record("norev", None, target=dest / "norev"),
        record("missing", "v1", target=dest / "missing"),
        record("other", "v1", target=tmp_path / "elsewhere" / "other"),
    ]
    rows = index(
        ("same", "v1"),
        ("diff", "v2"),
        ("lock", "v1"),
        ("lockdiff", "v2"),
        ("norev", "v1"),
    )
    monkeypatch.setattr(management, "installed", lambda: records)
    monkeypatch.setattr(management, "read", lambda p: rows)

    status = management.Manager(dest).status()
    assert status["token"]
    assert status["index_available"] is True
    by_id = {item["id"]: item for item in status["installed"]}
    assert "other" not in by_id
    assert by_id["same"]["state"] == "same"
    assert by_id["same"]["catalog"] == "v1"
    assert by_id["diff"]["state"] == "different"
    assert by_id["diff"]["catalog"] == "v2"
    assert by_id["lock"]["state"] == "locked"
    assert by_id["lock"]["pin"] == "v1"
    assert by_id["lockdiff"]["state"] == "locked"
    assert by_id["lockdiff"]["reason"] == "pinned"
    assert by_id["norev"]["state"] == "unknown"
    assert by_id["norev"]["reason"] == "missing_revision"
    assert by_id["missing"]["state"] == "unknown"
    assert by_id["missing"]["reason"] == "missing_entry"
    assert status["summary"] == {
        "same": 1,
        "different": 1,
        "locked": 2,
        "unknown": 2,
        "total": 6,
    }
    # The endpoint reports differences, never an "upgrade available" claim.
    assert all(
        "upgrade" not in key and "update" not in key
        for item in status["installed"]
        for key in item
    )


@pytest.mark.parametrize("broken", [None, "raise"])
def test_status_missing_or_unreadable_index(tmp_path, monkeypatch, broken):
    dest = tmp_path / "managed"
    monkeypatch.setattr(
        management,
        "installed",
        lambda: [record("a", "v1", target=dest / "a")],
    )

    def read(path):
        if broken == "raise":
            raise ValueError("bad index")

    monkeypatch.setattr(management, "read", read)
    status = management.Manager(dest).status()
    assert status["index_available"] is False
    item = status["installed"][0]
    assert item["state"] == "unknown"
    assert item["reason"] == "missing_index"
    assert item["catalog"] is None
    assert status["summary"]["unknown"] == 1


def test_read_only_status_does_not_touch_local_records(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("read-only mode must not access local records")

    monkeypatch.setattr(management, "installed", fail)
    monkeypatch.setattr(management, "read", fail)
    status = management.Manager(None).status()
    assert status == {
        "token": None,
        "installed": [],
        "summary": {"same": 0, "different": 0, "locked": 0, "unknown": 0, "total": 0},
        "index_available": False,
    }


def test_read_only_apply_rejected_without_local_access(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("read-only mode must not access local records")

    monkeypatch.setattr(management, "installed", fail)
    monkeypatch.setattr(management, "read", fail)
    with pytest.raises(ValueError):
        management.Manager(None).apply({"id": "a", "action": "install"}, "token")


def test_apply_missing_index(tmp_path, monkeypatch):
    monkeypatch.setattr(management, "read", lambda p: None)
    manager = management.Manager(tmp_path)
    with pytest.raises(ValueError, match="索引"):
        manager.apply({"id": "a", "action": "install"}, manager.token)


def test_apply_missing_index_allows_uninstall(tmp_path, monkeypatch):
    import skillhub

    dest = tmp_path / "managed"
    monkeypatch.setattr(
        management,
        "installed",
        lambda: [record("a", "v1", target=dest / "demo")],
    )
    monkeypatch.setattr(management, "read", lambda p: None)
    seen = []

    def change(row, dest_arg, cmd, preview):
        seen.append((row, cmd, preview))
        return {
            "action": cmd,
            "revision": row["commit_sha"],
            "files": [],
            "target": str(dest_arg / row["name"]),
            "license": row["license"],
            "hash": "h",
            "preview": preview,
        }

    monkeypatch.setattr(skillhub, "manage", change)
    manager = management.Manager(dest)
    with pytest.raises(ValueError, match="索引"):
        manager.apply({"id": "a", "action": "update"}, manager.token)
    plan = manager.apply({"id": "a", "action": "uninstall"}, manager.token)
    assert plan["confirm"]
    assert seen[0][1] == "uninstall" and seen[0][2] is True
    assert seen[0][0]["name"] == "demo"


def test_apply_locked_update_explains_pin(tmp_path, monkeypatch):
    import skillhub

    monkeypatch.setattr(management, "read", lambda p: [{"id": "a"}])

    def locked(*args):
        raise ValueError("version locked")

    monkeypatch.setattr(skillhub, "manage", locked)
    manager = management.Manager(tmp_path)
    with pytest.raises(ValueError, match="--pin"):
        manager.apply({"id": "a", "action": "update"}, manager.token)


def test_apply_keeps_preview_confirmation(tmp_path, monkeypatch):
    import skillhub

    monkeypatch.setattr(management, "read", lambda p: [{"id": "a"}])
    calls = []

    def change(row, dest, cmd, preview):
        calls.append(preview)
        return {
            "action": cmd,
            "revision": "v2",
            "files": ["SKILL.md"],
            "target": "x",
            "license": "MIT",
            "hash": "h",
            "preview": preview,
        }

    monkeypatch.setattr(skillhub, "manage", change)
    manager = management.Manager(tmp_path)
    body = {"id": "a", "action": "update"}
    plan = manager.apply(body, manager.token)
    assert plan["confirm"]
    assert plan["preview"] is True
    assert calls == [True]
    # Repeating the preview request never applies the change.
    again = manager.apply(body, manager.token)
    assert again["confirm"] != plan["confirm"]
    assert calls == [True, True]
    body["confirm"] = plan["confirm"]
    result = manager.apply(body, manager.token)
    assert calls == [True, True, True, False]
    assert result["preview"] is False
    with pytest.raises(ValueError):
        manager.apply(body, manager.token)


def test_apply_missing_entry_allows_uninstall_only(tmp_path, monkeypatch):
    import skillhub

    dest = tmp_path / "managed"
    monkeypatch.setattr(
        management,
        "installed",
        lambda: [record("gone", "v1", target=dest / "demo")],
    )
    monkeypatch.setattr(management, "read", lambda p: [])
    seen = []

    def change(row, dest_arg, cmd, preview):
        seen.append((row, cmd, preview))
        return {
            "action": cmd,
            "revision": row["commit_sha"],
            "files": [],
            "target": str(dest_arg / row["name"]),
            "license": row["license"],
            "hash": "h",
            "preview": preview,
        }

    monkeypatch.setattr(skillhub, "manage", change)
    manager = management.Manager(dest)
    with pytest.raises(ValueError, match="无效操作"):
        manager.apply({"id": "gone", "action": "update"}, manager.token)
    plan = manager.apply({"id": "gone", "action": "uninstall"}, manager.token)
    assert plan["confirm"]
    row, cmd, preview = seen[0]
    assert cmd == "uninstall" and preview is True
    assert row["id"] == "gone" and row["name"] == "demo"
    manager.apply(
        {"id": "gone", "action": "uninstall", "confirm": plan["confirm"]},
        manager.token,
    )
    assert seen[-1][2] is False
