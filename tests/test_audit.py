import json
from pathlib import Path

import pytest

import lifecycle
import registry as reg
import services
import skillhub


def test_search_literals():
    rows = reg.read("catalog/index.json")
    assert services.search(rows, "文")
    matches = services.search(rows, "A/B")
    assert len(matches) < len(rows)
    assert all("a/b" in json.dumps(x, ensure_ascii=False).casefold() for x in matches)
    assert (
        services.search(rows, "openai/skills PDF")[0]["repository"] == "openai/skills"
    )
    assert services.search(rows, "  pdf  ")[0]["name"] == "pdf"
    assert services.search(rows, "文献检索")[0]["name"] == "literature-review"


def test_same_files_new_revision(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    dest = tmp_path / "installed"
    row = {
        "id": "a",
        "name": "demo",
        "source_url": "test",
        "security_status": "UNREVIEWED",
        "license": "MIT",
        "commit_sha": "v1",
    }

    def run(cmd, pin=None):
        return lifecycle.change(
            row, dest, cmd, False, lambda _: {"SKILL.md": b"ok"}, pin
        )

    run("install", "v1")
    row["commit_sha"] = "v2"
    run("update", "v2")
    assert lifecycle.installed()[0]["revision"] == "v2"
    assert lifecycle.installed()[0]["pin"] == "v2"
    run("rollback")
    assert lifecycle.installed()[0]["pin"] == "v1"
    with pytest.raises(ValueError):
        run("update")
    assert (dest / "demo/SKILL.md").read_bytes() == b"ok"


def test_bad_index():
    row = reg.read("catalog/index.json")[0]
    for patch in [
        {"source_url": row["source_url"] + "x"},
        {"duplicate_of": row["id"]},
        {"primary_category": "missing"},
        {"security_status": "REVIEW_REQUIRED", "findings": []},
    ]:
        with pytest.raises(ValueError):
            skillhub.validate([dict(row, **patch)])


def test_mismatched_package(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    r = {
        "id": "x",
        "name": "demo",
        "source_url": "test",
        "security_status": "UNREVIEWED",
        "license": "MIT",
        "commit_sha": "v1",
    }
    dest = tmp_path / "config"
    Path("config").mkdir()
    Path("pyproject.toml").touch()
    with pytest.raises(ValueError):
        lifecycle.change(r, dest, "install", True, lambda _: {"SKILL.md": b"text"})


def test_schema_numbers():
    schema = json.loads(Path("catalog/schema.json").read_text(encoding="utf8"))
    assert "documentation_score" in schema["required"]


def test_archive_manifest(monkeypatch):
    row = next(r for r in reg.read("catalog/index.json") if r["local_path"])
    monkeypatch.setattr(reg, "read", lambda *args: {})
    with pytest.raises(ValueError):
        skillhub.package(row)


def test_failed_validation_preserves_index(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    reg.dump("catalog/index.json", [])

    def reject(rows):
        raise ValueError("invalid catalog")

    with pytest.raises(ValueError):
        reg.build([], validator=reject)
    assert reg.read("catalog/index.json") == []
    assert not Path("reports/latest.json").exists()


def test_force_download(tmp_path, monkeypatch):
    import zipfile

    monkeypatch.chdir(tmp_path)
    repo = "owner/repo"
    path = reg.cache(repo)
    path.parent.mkdir(parents=True)
    with zipfile.ZipFile(path, "w") as z:
        z.comment = b"a" * 40
    calls = []

    def fake(url, save=None):
        calls.append(save)
        return {"sha": "a" * 40}

    monkeypatch.setattr(reg, "get", fake)
    reg.sync(repo)
    reg.sync(repo, force=True)
    assert calls == [None, path]


def test_stats_and_rankings():
    rows = reg.read("catalog/index.json")
    for p in ("README.md", "README_EN.md"):
        assert f"{len(rows):,}" in Path(p).read_text(encoding="utf8")
    assert "收录时间" in Path("rankings/newest.md").read_text(encoding="utf8")
    assert "| **" in Path("rankings/documentation.md").read_text(encoding="utf8")


def test_observe_does_not_publish_errors(tmp_path, monkeypatch):
    from urllib.error import HTTPError

    import insights

    monkeypatch.chdir(tmp_path)
    rows = [{"repository": "a/one"}, {"repository": "b/two"}]
    monkeypatch.setattr(reg, "get", lambda _: {"private": False, "stargazers_count": 7})
    insights.observe(rows)
    files = [Path("rankings/repositories.md"), Path("catalog/repositories.json")]
    before = [p.read_bytes() for p in files]

    def partial(url):
        if url.endswith("/two"):
            raise HTTPError(url, 403, "quota", {}, None)
        return {"private": False, "stargazers_count": 12}

    monkeypatch.setattr(reg, "get", partial)
    with pytest.raises(RuntimeError):
        insights.observe(rows)
    assert before == [p.read_bytes() for p in files]
    assert reg.read("data/last-observation.json")["failures"]["b/two"]["status"] == 403


def test_markdown_files():
    import re
    from urllib.parse import unquote

    documents = list(Path(".").glob("*.md"))
    for folder in ["docs", "rankings", "categories", "reports"]:
        documents.extend(Path(folder).glob("*.md"))
    for doc in documents:
        for raw in re.findall(
            r'(?:\]\(|href="|src=")([^)"\s]+)', doc.read_text(encoding="utf8")
        ):
            if raw.startswith(("http:", "https:", "mailto:")):
                continue
            path, _, anchor = unquote(raw).partition("#")
            dest = doc.parent / path if path else doc
            assert dest.exists(), (doc, raw)
            if anchor:
                titles = re.findall(r"^#+ (.+)$", dest.read_text(encoding="utf8"), re.MULTILINE)
                assert anchor in [
                    re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
                    for title in titles
                ], (doc, raw)
