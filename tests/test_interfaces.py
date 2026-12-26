import io
import json
import sys
from types import SimpleNamespace

import pytest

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
