import json
import sys

import pytest

import catalog_view as view
import registry
import services
import skillhub


@pytest.fixture(scope="module")
def rows():
    return registry.read("catalog/index.json")


@pytest.mark.parametrize(("query", "expected"), [
    ("Ｅｘｃｅｌ表格", "xlsx"),
    ("Word文档", "docx"),
    ("PowerPoint", "pptx"),
    ("文献综述", "literature-review"),
    ("前端设计 anthropics/skills", "frontend-design"),
    ("openai/skills PDF", "pdf"),
    ("浏览器测试", "webapp-testing"),
])
def test_bilingual_queries(rows, query, expected):
    assert services.search(rows, query, unique=True)[0]["name"] == expected


def test_hints_never_change_literal_results():
    names = [{"name": "frontend-design"}, {"name": "frontend-design"}]
    for q in ("frontend-desgin", "frontend-desig", "frontend-dessign", "frontend-desugn"):
        assert view.suggestions(names, q) == ["frontend-design"]
    for q in ("frontend-design", "front-end-desing", "frontend/design", "c++"):
        assert not view.suggestions(names, q)
    assert not view.suggestions([{"name": "abcdef0123456780"}], "abcdef0123456789")


def test_license_clues_and_review_priority():
    assert view.license_state({"local_path": "skills/x"}) == "archived"
    assert view.license_state({"license_evidence": {"candidate": "MIT"}}) == "standard"
    assert view.license_state({"license_evidence": {"candidate": "LicenseRef-Test"}}) == "custom"
    assert view.license_state({}) == "unknown"
    row = {"findings": []}
    assert view.priority(row) == "none"
    row["findings"].append(["readme.MD", 1, "deletion"])
    assert view.priority(row) == "normal"
    row["findings"].append(["test.sh", 2, "deletion"])
    assert view.priority(row) == "high"


def test_local_review_is_bound_to_evidence(tmp_path, monkeypatch, rows):
    row = next(r for r in rows if r["findings"])
    monkeypatch.chdir(tmp_path)
    assert skillhub.review_history(row) == []
    with pytest.raises(ValueError):
        skillhub.review_history(row, "confirmed", " ", "tester")
    assert not list(tmp_path.iterdir())
    first = skillhub.review_history(row, "follow-up", "check context", "tester")
    assert first[0]["current"] and first[0]["evidence"]["findings"] == row["findings"]
    changed = dict(row, commit_sha="b" * 40)
    second = skillhub.review_history(changed, "false-positive", "documentation example", "tester")
    assert [x["current"] for x in second] == [False, True]
    assert changed["security_status"] == "REVIEW_REQUIRED"
    assert not skillhub.review_history(dict(changed, package_hash="x"))[-1]["current"]
    assert not skillhub.review_history(dict(changed, license_evidence={}))[-1]["current"]
    path = f"data/reviews/{row['id']}.json"
    registry.dump(path, [{}])
    with pytest.raises(ValueError):
        skillhub.review_history(row, "confirmed", "check context", "tester")
    assert registry.read(path) == [{}]


TRACE_EXPECTED = {
    "df40649896f4a853": {
        "name": "langsmith-fetch",
        "commit_sha": "be2a406907dbc61b73e6827ded415c96139d13a2",
        "package_hash": "093a0d7e858aaec74b2655bb174e16ad50bdd1b5616d68ab61111799afec0dca",
        "path": "langsmith-fetch/SKILL.md",
        "line_start": 484,
        "line_end": 484,
    },
    "c4a8e2faa054500c": {
        "name": "vercel-composition-patterns",
        "commit_sha": "18e8440f8e9eebe072fe1617bf19af957e942a97",
        "package_hash": "ebcda5408a870bdc834958b10a91deb965a67d8261b1676ee43caf0385934e86",
        "path": "skills/composition-patterns/SKILL.md",
        "line_start": 9,
        "line_end": 9,
    },
    "4d22a63f8b8e5b06": {
        "name": "vercel-react-best-practices",
        "commit_sha": "18e8440f8e9eebe072fe1617bf19af957e942a97",
        "package_hash": "3b61b2eccf57a7a768ab4c85ab83319f9b82a1845e0595f5b410307a1599ea0f",
        "path": "skills/react-best-practices/SKILL.md",
        "line_start": 4,
        "line_end": 4,
    },
    "3dc6f8af265f9b74": {
        "name": "vercel-react-native-skills",
        "commit_sha": "18e8440f8e9eebe072fe1617bf19af957e942a97",
        "package_hash": "8f5b55b2baab4a094ef6a4efb0929998145d1dfaedda34e15201fa00b5af211c",
        "path": "skills/react-native-skills/SKILL.md",
        "line_start": 8,
        "line_end": 8,
    },
    "c6f2346529a9b1cc": {
        "name": "vercel-react-view-transitions",
        "commit_sha": "18e8440f8e9eebe072fe1617bf19af957e942a97",
        "package_hash": "dbbc4334370e7b6167c1d785ab617c2f908264d91664b9711e696841093d1410",
        "path": "skills/react-view-transitions/SKILL.md",
        "line_start": 4,
        "line_end": 4,
    },
    "187be370d279d794": {
        "name": "vercel-optimize",
        "commit_sha": "18e8440f8e9eebe072fe1617bf19af957e942a97",
        "package_hash": "f0ea550d84accad18f0e6241842007e3b30b3c592f865a3771761fef56c087bc",
        "path": "skills/vercel-optimize/README.md",
        "line_start": 89,
        "line_end": 91,
    },
    "266856eafd7414e2": {
        "name": "twitter-algorithm-optimizer",
        "commit_sha": "be2a406907dbc61b73e6827ded415c96139d13a2",
        "package_hash": "47559a917d487b3cf9b995b8d41b55c79ea294956706f8e66e1e8e76eec6e072",
        "path": "twitter-algorithm-optimizer/SKILL.md",
        "line_start": 4,
        "line_end": 4,
    },
    "5146b0aee53df78b": {
        "name": "skill-share",
        "commit_sha": "be2a406907dbc61b73e6827ded415c96139d13a2",
        "package_hash": "6be6738551488389f8db461690fd42cbd6b2d4ae96c40dd1721cf8bb5ecf860f",
        "path": "skill-share/SKILL.md",
        "line_start": 4,
        "line_end": 4,
    },
}


@pytest.fixture
def reviewed_rows():
    # A future sync may legitimately replace all eight reviewed revisions.
    return [
        {
            "id": uid, "name": item["name"], "commit_sha": item["commit_sha"],
            "package_hash": item["package_hash"], "license": "unknown",
            "local_path": None, "security_status": "UNREVIEWED", "findings": [],
            "description": "", "repository": "org/demo", "categories": [],
            "documentation_score": 0,
        }
        for uid, item in TRACE_EXPECTED.items()
    ]


def test_license_trace_is_bound_to_reviewed_snapshot(reviewed_rows):
    described = [view.describe(row) for row in reviewed_rows]
    traced = {row["id"]: row for row in described if "license_trace" in row}
    assert set(traced) == set(TRACE_EXPECTED)
    for uid, expected in TRACE_EXPECTED.items():
        row = traced[uid]
        trace = row["license_trace"]
        assert trace["id"] == uid == row["id"]
        assert trace["commit_sha"] == expected["commit_sha"] == row["commit_sha"]
        assert trace["package_hash"] == expected["package_hash"] == row["package_hash"]
        assert trace["path"] == expected["path"]
        assert (trace["line_start"], trace["line_end"]) == (
            expected["line_start"], expected["line_end"],
        )
        assert trace["clue"] and trace["needs_confirmation"]
        assert trace["reviewed_on"] == "2026-12-27"
        assert trace["url"].startswith(
            f"https://github.com/{trace['repository']}/blob/{trace['commit_sha']}/{trace['path']}#L"
        )
        assert row["license_state"] == "unknown"
        assert row["license"] == "unknown"
        assert row["local_path"] is None
        assert row["security_status"] == "UNREVIEWED"
        assert row["review_priority"] == "none"


@pytest.mark.parametrize("field", ["id", "commit_sha", "package_hash"])
def test_license_trace_expires_when_binding_changes(reviewed_rows, field):
    original = reviewed_rows[0]
    changed = dict(view.describe(original), **{field: "0" * len(original[field])})
    described = view.describe(changed)
    assert "license_trace" not in described
    stale = view.license_trace(changed)
    assert stale is None
    assert described["license_state"] == view.license_state(original) == "unknown"
    assert "license_trace" not in original
    assert view.describe(original)["license_trace"]["id"] == original["id"]


def test_license_trace_copy_does_not_mutate_evidence(reviewed_rows):
    row = reviewed_rows[0]
    first = view.describe(row)["license_trace"]
    clue = first["clue"]
    first["clue"] = "changed"
    assert view.describe(row)["license_trace"]["clue"] == clue


def test_cli_reports_license_trace_without_changing_classification(
    tmp_path, monkeypatch, capsys, reviewed_rows,
):
    source = reviewed_rows[0]
    row = dict(source, findings=[["check.sh", 1, "deletion"]])
    monkeypatch.chdir(tmp_path)
    registry.dump("config/sources.yaml", [])
    registry.dump("catalog/schema.json", {})
    registry.dump("catalog/index.json", [row])
    commands = [
        ["info", row["id"]],
        ["list", "--license-state", "unknown", "--json"],
        ["search", row["name"], "--license-state", "unknown", "--json"],
        ["audit", "--priority", "high", "--json"],
    ]
    for args in commands:
        monkeypatch.setattr(sys, "argv", ["skillhub", *args])
        skillhub.main()
        result = json.loads(capsys.readouterr().out)
        match = next(r for r in result if r["id"] == row["id"])
        assert match["license_trace"]["id"] == row["id"]
        assert match["license_state"] == "unknown"
        assert match["license"] == "unknown"
        assert match["local_path"] is None


def test_audit_filters_and_private_history(tmp_path, monkeypatch, capsys, rows):
    monkeypatch.chdir(tmp_path)
    registry.dump("config/sources.yaml", [])
    registry.dump("catalog/schema.json", {})
    registry.dump("catalog/index.json", rows)
    monkeypatch.setattr(sys, "argv", ["skillhub", "audit", "--priority", "high", "--json"])
    skillhub.main()
    results = json.loads(capsys.readouterr().out)
    assert results and all(r["review_priority"] == "high" for r in results)
    uid = results[0]["id"]
    args = ["skillhub", "review", uid, "--decision", "follow-up", "--reason", "private-note"]
    monkeypatch.setattr(sys, "argv", args + ["--reviewer", "tester"])
    skillhub.main()
    assert json.loads(capsys.readouterr().out)[0]["current"]
    response = services.rpc({
        "id": 1, "method": "tools/call",
        "params": {"name": "get_security_report", "arguments": {"query": uid}},
    })
    text = response["result"]["content"][0]["text"]
    assert "private-note" not in text
    assert json.loads(text)[0]["review_priority"] == "high"
