import io
import json
import sys
from types import SimpleNamespace

import pytest

import lifecycle
import retrieval
import services
import skillhub


@pytest.fixture
def catalog(monkeypatch):
    base = {
        "id": "a",
        "name": "demo",
        "description": "pdf",
        "repository": "org/first",
        "package_hash": "same",
        "duplicate_of": None,
        "documentation_score": 5,
        "categories": ["office"],
        "findings": [],
    }
    rows = [base, dict(base, id="b2", repository="org/second", duplicate_of="a")]
    monkeypatch.setattr(skillhub.reg, "read", lambda *args: rows)
    monkeypatch.setattr(services, "read", lambda *args: rows)
    return rows


def cli(monkeypatch, capsys, *args):
    monkeypatch.setattr(sys, "argv", ["skillhub", *args, "--json"])
    skillhub.main()
    return json.loads(capsys.readouterr().out)


def test_filter_before_deduplicating(catalog, monkeypatch, capsys):
    for query in ("b2", "org/second pdf"):
        assert cli(monkeypatch, capsys, "search", query) == catalog[1:]
    assert cli(monkeypatch, capsys, "list") == catalog[:1]
    assert cli(monkeypatch, capsys, "compare", "b2", "a") == catalog[::-1]


@pytest.mark.parametrize(
    "args",
    [
        ("compare", "a"),
        ("compare", "a", "a"),
        ("info", "a", "b2"),
        ("related",),
        ("related", "a", "b2"),
        ("related", "a", "--category", "office"),
        ("related", "a", "--limit", "0"),
        ("serve", "--port", "65536"),
    ],
)
def test_cli_usage_errors(args, catalog, monkeypatch, capsys):
    with pytest.raises(SystemExit) as error:
        cli(monkeypatch, capsys, *args)
    assert error.value.code == 2


def test_missing_workspace_and_index(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit):
        cli(monkeypatch, capsys, "doctor")
    assert "OpenSkillsHub" in capsys.readouterr().err
    for filename in ("config/sources.yaml", "catalog/schema.json"):
        path = tmp_path / filename
        path.parent.mkdir()
        path.touch()
    with pytest.raises(SystemExit):
        cli(monkeypatch, capsys, "validate")
    assert "catalog/index.json" in capsys.readouterr().err


def test_mcp_stream_recovers_and_preserves_ids(catalog, monkeypatch, capsys):
    def call(mid, name, query):
        return json.dumps(
            {"id": mid, "method": "tools/call", "params": {"name": name, "arguments": {"query": query}}}
        )

    lines = [
        "{",
        call(1, "search_skills", 5),
        call(2, "compare_skills", "a"),
        call(3, "compare_skills", "b2 a"),
        call(4, "search_skills", "pdf"),
        '{"method":"notifications/initialized"}',
    ]
    monkeypatch.setattr(sys, "stdin", SimpleNamespace(buffer=io.BytesIO("\n".join(lines).encode())))
    services.mcp()
    results = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [r["id"] for r in results] == [None, 1, 2, 3, 4]
    assert [r["error"]["code"] for r in results[:3]] == [-32700, -32602, -32602]
    assert json.loads(results[3]["result"]["content"][0]["text"]) == catalog[::-1]
    assert json.loads(results[4]["result"]["content"][0]["text"]) == catalog[:1]


@pytest.mark.parametrize(("query", "expected"), [
    ("代码评审 github/awesome-copilot", "code-review"),
    ("系统化调试 obra/superpowers", "systematic-debugging"),
    ("持续集成", "ci-cd-and-automation"),
    ("数据可视化", "matplotlib"),
    ("并行子代理", "dispatching-parallel-agents"),
])
def test_chinese_alias_cli(monkeypatch, capsys, query, expected):
    results = cli(monkeypatch, capsys, "search", query, "--limit", "1")
    assert results[0]["name"] == expected


def test_related_cli(monkeypatch, capsys):
    uid = "b6d1a4791d87b89a"
    results = cli(monkeypatch, capsys, "related", uid)
    assert 1 <= len(results) <= 5
    assert all(r["id"] != uid and r["findings"] == [] for r in results)
    assert cli(monkeypatch, capsys, "related", uid, "--limit", "1") == results[:1]
    params = {"name": "related_skills", "arguments": {"query": uid}}
    request = {"method": "tools/call", "id": 1, "params": params}
    response = services.rpc(request)
    assert json.loads(response["result"]["content"][0]["text"]) == results
    params["arguments"]["query"] = "missing"
    assert services.rpc(request)["error"]["code"] == -32602
    with pytest.raises(SystemExit) as error:
        cli(monkeypatch, capsys, "related", "unknown")
    assert error.value.code == 2


def test_rpc_notification_and_request_id_semantics():
    assert services.rpc({"jsonrpc": "2.0", "method": "ping"}) is None
    response = services.rpc({"jsonrpc": "2.0", "id": None, "method": "ping"})
    assert response == {"jsonrpc": "2.0", "id": None, "result": {}}
    invalid = services.rpc({"jsonrpc": "2.0", "id": 7, "method": 5})
    assert invalid["id"] == 7
    assert invalid["error"]["code"] == -32600
    assert services.rpc({"jsonrpc": "2.0", "method": 5})["id"] is None
    assert services.rpc({"jsonrpc": "2.0", "id": [], "method": "ping"})["error"]["code"] == -32600


def test_mcp_lookups_and_security_reports_are_not_truncated(catalog):
    catalog.append(dict(catalog[0], id="c3", package_hash="other"))

    def call(name, query):
        response = services.rpc(
            {
                "id": 1,
                "method": "tools/call",
                "params": {"name": name, "arguments": {"query": query}},
            }
        )
        assert "result" in response, response
        return json.loads(response["result"]["content"][0]["text"])

    assert [r["id"] for r in call("get_skill_details", "c3 a b2")] == ["c3", "a", "b2"]
    report = call("get_security_report", "b2 c3 a")
    assert [r["id"] for r in report] == ["b2", "c3", "a"]
    assert {"license_state", "review_priority"} <= report[0].keys()
    invalid = services.rpc(
        {
            "id": 1,
            "method": "tools/call",
            "params": {"name": "compare_skills", "arguments": {"query": "c3 a b2"}},
        }
    )
    assert invalid["error"]["code"] == -32602


def test_workspace_mcp_tools_accept_absolute_catalog_root(tmp_path, monkeypatch):
    row = {
        "id": "arch",
        "name": "demo",
        "description": "pdf",
        "repository": "org/first",
        "package_hash": "pkg",
        "duplicate_of": None,
        "documentation_score": 5,
        "categories": ["office"],
        "findings": [],
        "local_path": "skills/community/obra/arch",
        "commit_sha": "new",
    }
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(services, "read", lambda *args: [row])
    monkeypatch.setattr(lifecycle, "installed", lambda: [{"id": "arch", "revision": "old"}])

    def call(name, query, root):
        response = services.rpc(
            {
                "id": 1,
                "method": "tools/call",
                "params": {"name": name, "arguments": {"query": query}},
            },
            root,
        )
        return json.loads(response["result"]["content"][0]["text"])

    assert call("get_install_instructions", " arch ", tmp_path) == [
        "skillhub install arch --agent codex --dry-run"
    ]
    installed = [{"id": "arch", "revision": "old", "catalog": "new"}]
    assert call("list_installed_skills", "", tmp_path) == installed
    assert call("check_skill_updates", "", tmp_path) == installed
    other = tmp_path / "other"
    assert call("get_install_instructions", "arch", other) == []
    assert call("list_installed_skills", "", other) == []


def test_workflow_empty_query_and_minimal_rows():
    rows = [
        {
            "id": "a",
            "name": "demo",
            "description": "pdf",
            "repository": "org/first",
            "package_hash": "same",
            "duplicate_of": None,
            "documentation_score": 5,
            "categories": ["office"],
            "findings": [],
        }
    ]
    assert retrieval.workflow(rows, "") == []
    assert retrieval.workflow(rows, "  ") == []
    assert retrieval.workflow(rows, "pdf") == [
        {
            "step": "pdf",
            "match": "a",
            "name": "demo",
            "source": None,
            "archived": False,
            "reason": "pdf",
            "status": None,
        }
    ]


def test_vector_empty_rows_and_invalid_cache(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    calls = []
    monkeypatch.setattr(
        retrieval, "embed", lambda texts, model: calls.append((texts, model)) or []
    )
    assert retrieval.vector([], "pdf", "model") == []
    assert calls == []

    cache = tmp_path / "data/vectors" / (retrieval.reg.sha(b"model") + ".json")
    cache.parent.mkdir(parents=True)
    cache.write_text("[]", encoding="utf8")
    monkeypatch.setattr(retrieval, "embed", lambda texts, model: [[1, 0] for _ in texts])
    rows = [{"id": "a", "name": "pdf", "description": "pdf"}]
    assert retrieval.vector(rows, "pdf", "model") == rows
    key = next(iter(retrieval.reg.read(cache)))
    for broken in ("{", json.dumps({key: [1]}), json.dumps({key: ["bad", 0]})):
        cache.write_text(broken, encoding="utf8")
        assert retrieval.vector(rows, "pdf", "model") == rows
        assert retrieval.reg.read(cache)[key] == [1, 0]
