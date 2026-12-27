import json
import sys
from pathlib import Path

import pytest

import lifecycle
import registry as reg
import skill_batch as batch
import skillhub


@pytest.fixture
def sample(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    rows = [
        {
            "id": char * 16,
            "name": name,
            "license": "MIT",
            "source_url": "test",
            "commit_sha": char * 40,
            "security_status": "UNREVIEWED",
        }
        for char, name in [("a", "alpha"), ("b", "beta")]
    ]
    return rows, tmp_path / "managed", [row["id"] for row in rows]


def load(row):
    return {"SKILL.md": row["name"].encode()}


def apply(sample, action):
    rows, dest, ids = sample
    preview = batch.run(rows, dest, action, ids, load)
    return batch.run(rows, dest, action, ids, load, confirm=preview["confirm"])


def test_batch_preview_and_round_trip(sample):
    rows, dest, ids = sample
    preview = batch.run(rows, dest, "install", ids, load)
    assert preview["preview"] and len(preview["plans"]) == 2
    with pytest.raises(ValueError):
        batch.run(rows, dest / "other", "install", ids, load, confirm=preview["confirm"])
    with pytest.raises(ValueError):
        batch.run(rows, dest, "install", ids[::-1], load, confirm=preview["confirm"])
    assert not dest.exists() and not Path("data").exists()
    assert not apply(sample, "install")["preview"]
    manifest = batch.export_manifest(dest)
    assert all(set(x) == {"id", "hash", "revision", "pin"} for x in manifest["skills"])
    reg.dump("portable.json", manifest)
    apply(sample, "uninstall")
    assert not lifecycle.installed() and not list(dest.iterdir())
    other = dest.parent / "restored"
    opts = {"manifest": "portable.json"}
    preview = batch.run(rows, other, "install", [], load, **opts)
    batch.run(rows, other, "install", [], load, confirm=preview["confirm"], **opts)
    assert batch.export_manifest(other) == manifest
    assert not list(dest.iterdir())


def test_pins_and_manifest_validation(sample):
    rows, dest, _ = sample
    lifecycle.change(rows[0], dest, "install", False, load, rows[0]["commit_sha"])
    doc = batch.export_manifest(dest)
    reg.dump("config.json", doc)
    preview = batch.run(rows, "new", "install", [], load, manifest="config.json")
    assert preview["plans"][0]["pin"] == rows[0]["commit_sha"]
    for change in [{"target": "other"}, {"hash": "0" * 64}, {"revision": "1" * 40}, {"pin": "bad"}]:
        reg.dump("bad.json", {"version": 1, "skills": [doc["skills"][0] | change]})
        with pytest.raises(ValueError):
            batch.run(rows, "new", "install", [], load, manifest="bad.json")
    assert not Path("new").exists()


def test_all_items_checked_before_writes(sample):
    rows, dest, ids = sample
    for bad in [[], ids * 2, ids + ["missing"]]:
        with pytest.raises(ValueError):
            batch.run(rows, dest, "install", bad, load)
    with pytest.raises(ValueError):
        batch.run([rows[0], dict(rows[1], name="alpha")], dest, "install", ids, load)
    assert not dest.exists()
    apply(sample, "install")
    (dest / "beta/SKILL.md").write_bytes(b"edited")
    with pytest.raises(ValueError):
        batch.export_manifest(dest)
    with pytest.raises(ValueError):
        apply(sample, "uninstall")
    assert (dest / "alpha/SKILL.md").is_file()


@pytest.mark.parametrize("action", ["install", "uninstall"])
def test_rollback_on_second_write_error(sample, monkeypatch, action):
    rows, dest, ids = sample
    if action == "uninstall":
        apply(sample, "install")
    before = lifecycle.installed()
    original = lifecycle.change

    def fail(row, dest, cmd, preview, *args, **kwargs):
        if not preview and row["id"] == ids[1]:
            assert len(lifecycle.installed()) == 1
            raise OSError("simulated failure")
        return original(row, dest, cmd, preview, *args, **kwargs)

    monkeypatch.setattr(lifecycle, "change", fail)
    with pytest.raises(OSError, match="simulated"):
        apply(sample, action)
    assert lifecycle.installed() == before
    for row in rows:
        folder = dest / row["name"]
        if before:
            assert lifecycle.contents(folder) == load(row)
        else:
            assert not folder.exists()


def test_real_catalog_cli_preview(tmp_path, monkeypatch, capsys):
    ids = [r["id"] for r in reg.read("catalog/index.json") if r["local_path"]][:2]
    dest = tmp_path / "copies"
    args = ["skillhub", "batch-install", *ids, "--dest", str(dest)]
    monkeypatch.setattr(sys, "argv", args)
    skillhub.main()
    result = json.loads(capsys.readouterr().out)
    assert [p["id"] for p in result["plans"]] == ids
    assert not dest.exists()
    monkeypatch.setattr(sys, "argv", args + ["--dry-run", "--confirm", result["confirm"]])
    with pytest.raises(SystemExit):
        skillhub.main()
    assert not dest.exists()


def test_second_receipt_failure_restores_first_item(sample, monkeypatch):
    rows, dest, _ = sample
    original = reg.dump

    def save(path, data):
        if data["id"] == rows[1]["id"]:
            raise PermissionError("simulated read-only record")
        original(path, data)

    monkeypatch.setattr(reg, "dump", save)
    with pytest.raises(PermissionError):
        apply(sample, "install")
    assert not list(dest.iterdir())
    assert not lifecycle.installed()


def test_changed_package_invalidates_token(sample):
    rows, dest, ids = sample
    preview = batch.run(rows, dest, "install", ids, load)
    with pytest.raises(ValueError):
        batch.run(rows, dest, "install", ids, lambda _: {"SKILL.md": b"new"}, confirm=preview["confirm"])
    assert not dest.exists()


def test_manifest_rejects_ambiguous_or_oversized_input(tmp_path):
    path = tmp_path / "bad.json"
    for content in [b'{"version":2,"version":1,"skills":[]}', b" " * 65537, b"null"]:
        path.write_bytes(content)
        with pytest.raises(ValueError):
            batch.read_manifest(path)


def test_manifest_enforces_selection_bounds(tmp_path, sample):
    rows, dest, _ = sample
    entry = {"id": "a" * 16, "revision": "a" * 40, "hash": "a" * 64, "pin": None}
    docs = [
        {"version": 1, "skills": []},
        {"version": 1, "skills": [entry, entry]},
        {
            "version": 1,
            "skills": [{**entry, "id": f"{i:016x}"} for i in range(101)],
        },
    ]
    for i, doc in enumerate(docs):
        path = tmp_path / f"bad-{i}.json"
        reg.dump(path, doc)
        with pytest.raises(ValueError):
            batch.read_manifest(path)
        with pytest.raises(ValueError):
            batch.run(rows, dest, "install", [], load, manifest=path)
    assert not dest.exists()


@pytest.mark.parametrize(
    "filename", ["../escape", "nested/SKILL.md", "nested\\SKILL.md", "CON", ".", ""]
)
def test_preview_rejects_unsafe_package_paths(sample, filename):
    rows, dest, ids = sample

    def bad_load(row):
        return {"SKILL.md": b"ok"} if row["name"] == "alpha" else {filename: b"x"}

    with pytest.raises(ValueError):
        batch.run(rows, dest, "install", ids, bad_load)
    assert not dest.exists() and not Path("data").exists()


def test_pinned_manifest_migration_result_keeps_pin(sample):
    rows, dest, _ = sample
    uid = rows[0]["id"]
    lifecycle.change(rows[0], dest, "install", False, load, rows[0]["commit_sha"])
    doc = batch.export_manifest(dest)
    reg.dump("pinned.json", doc)
    other = dest.parent / "pinned-restored"
    opts = {"manifest": "pinned.json"}
    preview = batch.run(rows, other, "install", [], load, **opts)
    assert preview["plans"][0]["pin"] == rows[0]["commit_sha"]
    result = batch.run(
        rows, other, "install", [], load, confirm=preview["confirm"], **opts
    )
    assert result["plans"][0]["pin"] == rows[0]["commit_sha"]
    record = reg.read(lifecycle.record_path(other / rows[0]["name"]))
    assert record["pin"] == rows[0]["commit_sha"]
    assert batch.export_manifest(other) == doc
    uninstall = batch.run(rows, other, "uninstall", [uid], load)
    assert uninstall["plans"][0]["pin"] == rows[0]["commit_sha"]
    done = batch.run(
        rows, other, "uninstall", [uid], load, confirm=uninstall["confirm"]
    )
    assert done["plans"][0]["pin"] == rows[0]["commit_sha"]


def test_cli_preview_confirm_and_export(sample, monkeypatch, capsys):
    rows, dest, ids = sample
    reg.dump("catalog/index.json", rows)
    reg.dump("config/sources.yaml", [])
    reg.dump("catalog/schema.json", {})
    monkeypatch.setattr(skillhub, "package", load)

    def cli(*args):
        monkeypatch.setattr(sys, "argv", ["skillhub", *args, "--dest", str(dest)])
        skillhub.main()
        return json.loads(capsys.readouterr().out)

    token = cli("batch-install", *ids)["confirm"]
    assert not cli("batch-install", *ids, "--confirm", token)["preview"]
    assert len(cli("export-manifest")["skills"]) == 2
    token = cli("batch-uninstall", *ids)["confirm"]
    cli("batch-uninstall", *ids, "--confirm", token)
    assert not list(dest.iterdir()) and not lifecycle.installed()
