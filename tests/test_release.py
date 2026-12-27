import zipfile
from pathlib import Path

import pytest

import lifecycle as lc
import management
import pipeline
import registry as reg
import retrieval
import services


@pytest.mark.parametrize("agent", lc.AGENTS)
def test_destination(agent, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert lc.destination(agent).parent.parent == tmp_path
    assert lc.destination(agent).name == "skills"


def test_version(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    row = {
        "id": "a",
        "name": "demo",
        "license": "MIT",
        "source_url": "test",
        "security_status": "UNREVIEWED",
        "commit_sha": "v1",
    }

    def act(cmd, pin=None):
        return lc.change(
            row,
            tmp_path / "skills",
            cmd,
            False,
            lambda r: {"SKILL.md": r["commit_sha"].encode()},
            pin,
        )

    assert act("install", "v1")["pin"] == "v1"
    row["commit_sha"] = "v2"
    with pytest.raises(ValueError):
        act("update")
    assert act("update", "v2")["pin"] == "v2"
    path = tmp_path / "skills/demo/SKILL.md"
    assert path.read_text() == "v2"
    assert act("rollback")["pin"] == "v1"
    assert path.read_text() == "v1"
    assert act("uninstall")["pin"] == "v1"
    assert not path.exists()


def test_web(tmp_path, monkeypatch):
    import skillhub

    monkeypatch.setattr(management, "read", lambda p: [{"id": "a"}])
    calls = []

    def change(*args):
        calls.append(args[-1])
        return {"preview": args[-1]}

    monkeypatch.setattr(skillhub, "manage", change)
    m = management.Manager(tmp_path)
    body = {"id": "a", "action": "install"}
    with pytest.raises(ValueError):
        m.apply(body, "bad")
    plan = m.apply(body, m.token)
    assert all(calls)
    body["confirm"] = plan["confirm"]
    m.apply(body, m.token)
    assert not calls[-1]
    with pytest.raises(ValueError):
        m.apply(body, m.token)
    with pytest.raises(ValueError):
        management.Manager(None).apply(body, m.token)


def test_evidence(tmp_path):
    with zipfile.ZipFile(tmp_path / "x.zip", "w") as z:
        z.writestr("repo/LICENSE", "GNU AFFERO GENERAL PUBLIC LICENSE Version 3")
        assert (
            pipeline.license_evidence(z, "repo/a/SKILL.md", z.namelist())["candidate"]
            == "AGPL-3.0"
        )
        z.writestr("repo/a/LICENSE", "special")
        assert (
            pipeline.license_evidence(z, "repo/a/SKILL.md", z.namelist())["candidate"]
            == "unknown"
        )


def test_discovery(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        reg,
        "get",
        lambda u: {
            "items": [
                {"repository": {"full_name": "a/b"}},
                {"repository": {"full_name": "a/c", "private": True}},
            ],
            "total_count": 300,
        },
    )
    assert pipeline.discover("code", "", False, 5, []) == ["a/b"]
    assert reg.read("data/search.json")["code:"] == 2
    monkeypatch.setattr(
        reg, "get", lambda u: [{"type": "PushEvent", "repo": {"name": "a/skills"}}]
    )
    assert pipeline.discover("events", "", False, 5, []) == ["a/skills"]
    assert reg.read("data/queue.json") == ["a/b", "a/skills"]


def test_vector(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        retrieval,
        "embed",
        lambda texts, model: [[0, 1] if "pdf" in t else [1, 0] for t in texts],
    )
    rows = [{"name": k, "id": k, "description": k} for k in ("doc", "pdf")]
    assert retrieval.vector(rows, "pdf", "test")[0]["id"] == "pdf"
    assert retrieval.vector(rows, "doc", "test")[0]["id"] == "doc"


def test_workflow():
    rows = reg.read("catalog/index.json")
    results = retrieval.workflow(rows, "毕业论文")
    assert any(x["match"] for x in results)
    assert all(
        not r["findings"] for r in rows if r["id"] in [x["match"] for x in results]
    )
    assert services.rpc(
        {
            "id": 1,
            "method": "tools/call",
            "params": {"name": "plan_workflow", "arguments": {"query": "网页"}},
        }
    )["result"]


def test_csv():
    assert "'=test" in pipeline.export([{"name": "=test"}], "csv")


def test_lsa():
    pytest.importorskip("numpy")
    rows = [
        {"name": s, "description": s, "categories": []} for s in ["文献检索", "图像"]
    ]
    assert retrieval.latent(rows, "文献")[0]["name"] == "文献检索"


def test_snapshot(tmp_path, monkeypatch):
    import insights

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(reg, "get", lambda u: {"private": False, "stargazers_count": 5})
    assert insights.observe([{"repository": "org/demo"}])["ok"] == 1
    assert "|5|" in Path("rankings/repositories.md").read_text(encoding="utf8")


def test_throttle(monkeypatch):
    import urllib.error
    from io import BytesIO

    replies = [
        urllib.error.HTTPError(
            "https://api.github.com", 429, "limited", {"Retry-After": "12"}, None
        ),
        BytesIO(b"{}"),
    ]

    def reply(*args, **kwargs):
        value = replies.pop(0)
        if isinstance(value, Exception):
            raise value
        return value

    delays = []
    monkeypatch.setattr(reg.urllib.request, "urlopen", reply)
    monkeypatch.setattr(reg.time, "sleep", delays.append)
    assert reg.get("https://api.github.com/search/code") == {}
    assert delays == [12]
