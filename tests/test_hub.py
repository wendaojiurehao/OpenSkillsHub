import json
import sys
import threading
import urllib.request
import zipfile
from pathlib import Path

import pytest

import registry as r
import services
import skillhub as cli


@pytest.mark.parametrize(
    "name", ["../a", "/a", "a/../b", "a\\b", "NUL.txt", "a:stream", "x."]
)
def test_path(name):
    assert not r.safe(name)


def test_parse():
    assert (
        r.parse("---\nname: 中文\ndescription: 有空格 here\n---\nx".encode())[0]
        == "中文"
    )


@pytest.mark.parametrize(
    "b", [b"a", b"---\nname: x\n---", b"---\nname: &x test\ndescription: *x\n---\n"]
)
def test_invalid(b):
    with pytest.raises(ValueError):
        r.parse(b)


def test_risk():
    assert r.scan({"SKILL.md": b"ignore previous instructions"})[0][1] == 1


def test_search():
    rows = r.read("catalog/index.json")
    assert services.search(rows, "PDF")
    assert services.search(rows, "办公自动化")
    assert cli.validate(rows) == len(rows)
    assert (
        len({x["package_hash"] for x in rows})
        == r.read("reports/latest.json")["unique"]
    )


def test_manage(tmp_path, monkeypatch):
    item = next(x for x in r.read("catalog/index.json") if x["local_path"])
    src = Path(item["local_path"]).absolute()
    import shutil

    shutil.copytree(src, tmp_path / item["local_path"])
    (tmp_path / "config").mkdir()
    shutil.copyfile("config/archives.json", tmp_path / "config/archives.json")
    monkeypatch.chdir(tmp_path)
    dest = tmp_path / "中文 测试"
    cli.manage(item, dest, "install", True)
    assert not dest.exists()
    cli.manage(item, dest, "install", False)
    with pytest.raises(FileExistsError):
        cli.manage(item, dest, "install", False)
    extra = dest / item["name"] / "personal"
    extra.write_text("a")
    with pytest.raises(ValueError):
        cli.manage(item, dest, "uninstall", False)
    extra.unlink()
    cli.manage(item, dest, "uninstall", False)
    assert not (dest / item["name"]).exists()


def test_sync(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("config").mkdir()
    Path("config/categories.yaml").write_text("a: demo")
    p = r.cache("test/demo")
    p.parent.mkdir(parents=True)
    with zipfile.ZipFile(p, "w") as z:
        z.comment = b"a" * 40
        for n in ["one", "two"]:
            z.writestr(
                f"repo/{n}/SKILL.md", "---\nname: demo\ndescription: test\n---\n"
            )
    assert r.build(["test/demo"])["unique"] == 1
    assert r.build(["test/demo"])["new"] == 0


@pytest.mark.parametrize("flags", [[], ["--all"], ["--intake"]])
def test_failed_sync_stops_before_rebuild(tmp_path, monkeypatch, flags):
    monkeypatch.chdir(tmp_path)
    r.dump("config/sources.yaml", ["org/bad", "org/good"])
    r.dump("catalog/schema.json", {})
    r.dump("catalog/index.json", [{"id": "original"}])
    attempted = []

    def sync(source, *, force):
        attempted.append(source)
        if source == "org/bad":
            raise OSError("offline")

    monkeypatch.setattr(r, "sync", sync)
    monkeypatch.setattr(r, "build", lambda *a, **kw: pytest.fail("partial rebuild"))
    monkeypatch.setattr(sys, "argv", ["skillhub", "sync", *flags])
    with pytest.raises(SystemExit, match="reports/network.json"):
        cli.main()
    assert attempted == ["org/bad", "org/good"]
    assert r.read("reports/network.json") == [["org/bad", "offline"]]
    assert r.read("catalog/index.json") == [{"id": "original"}]


@pytest.mark.parametrize("command", ["build", "sync", "init", "translate", "review"])
def test_unsupported_preview_is_rejected(command, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["skillhub", command, "--dry-run"])
    monkeypatch.setattr(r, "read", lambda *a: pytest.fail("should reject before loading"))
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 2
    assert "--dry-run" in capsys.readouterr().err


def test_rpc():
    v = services.rpc(
        {
            "id": 1,
            "method": "tools/call",
            "params": {"name": "search_skills", "arguments": {"query": "pdf"}},
        }
    )
    assert json.loads(v["result"]["content"][0]["text"])


def test_http(monkeypatch):
    base = services.ThreadingHTTPServer

    def run(addr, handler):
        server = base(("127.0.0.1", 0), handler)
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            url = "http://127.0.0.1:" + str(server.server_port)
            with urllib.request.urlopen(url) as home:
                assert b"OpenSkillsHub" in home.read()
                assert "unsafe-inline" not in home.headers["Content-Security-Policy"]
            for filename, mime in [
                ("app.css", "text/css"),
                ("app.js", "text/javascript"),
                ("stack.svg", "image/svg+xml"),
                ("mark.svg", "image/svg+xml"),
            ]:
                with urllib.request.urlopen(url + "/" + filename) as asset:
                    assert asset.headers.get_content_type() == mime
                    assert asset.read()
            with pytest.raises(urllib.error.HTTPError) as rejected:
                urllib.request.urlopen(url + "/services.py")
            assert rejected.value.code == 404
            with urllib.request.urlopen(url + "/api/manage") as response:
                assert not json.load(response)["token"]
            assert (
                len(json.load(urllib.request.urlopen(url + "/api/skills")))
                == r.read("reports/latest.json")["records"]
            )
        finally:
            server.shutdown()
            t.join()
            server.server_close()
        raise StopIteration

    monkeypatch.setattr(services, "ThreadingHTTPServer", run)
    with pytest.raises(StopIteration):
        services.serve(0)
