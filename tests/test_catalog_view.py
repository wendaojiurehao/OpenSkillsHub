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
